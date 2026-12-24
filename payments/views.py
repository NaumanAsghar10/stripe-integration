
import stripe
from django.conf import settings
from django.shortcuts import get_object_or_404

from rest_framework.views import APIView
from rest_framework.response import Response

from .models import Product
from .serializers import CheckoutSerializer

from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from .models import Product, Order

stripe.api_key = settings.STRIPE_SECRET_KEY


class CreateCheckoutSession(APIView):

    def post(self, request):

        serializer = CheckoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        product_id = serializer.validated_data['product_id']
        quantity = serializer.validated_data['quantity']

        product = get_object_or_404(
            Product,
            id=product_id,
            is_active=True
        )

        total_price = product.price * quantity

        order = Order.objects.create(
            product=product,
            quantity=quantity,
            total_amount=total_price
        )


        # Create Stripe Checkout Session
        session = stripe.checkout.Session.create(
            mode="payment", #other modes are subscription(charge recurring payments /subscription cycle automatically) and setup(save info dont create session yet) 
            mode="payment",
            metadata={
            "order_id": order.id
        },

    #enable adaptive pricing if want to charge after conversion from customers currency in usd ,conversion is handled by card issuer or bank
    #of customer 
            line_items=[
                {
                    "price_data": {
                        "currency": "usd",
                        "product_data": {
                            "name": product.name,
                        },
                        "unit_amount": int(product.price * 100),
                    },
                    "quantity": quantity,
                }
            ],
            #these endpoints dont exist yet in frontend 
            success_url="http://localhost:5173/success",
            cancel_url="http://localhost:5173/cancel",

            # idempotency_key=idempotency key is usually database order id 

        )

        order.stripe_session_id = session.id
        order.save()

        return Response({
            "checkout_url": session.url,
            "session_id": session.id,
        })

    #integrate stripe webhook for final confirmation of payment status ,stripe will push payment status to django after webhook in integrated





# view for webhook

@csrf_exempt
@require_POST
def stripe_webhook(request):

    payload = request.body

    sig_header = request.headers.get('Stripe-Signature')

    endpoint_secret = settings.STRIPE_WEBHOOK_SECRET

    try:
        event = stripe.Webhook.construct_event(
            payload,
            sig_header,
            endpoint_secret
        )

    except ValueError:
        return HttpResponse(status=400)

    except stripe.SignatureVerificationError:
        return HttpResponse(status=400)

    # Handle successful checkout
    if event['type'] == 'checkout.session.completed':

        session = event['data']['object']
        print(session)


        #printing detaials of response received from stripe after success.
        # print("Payment completed!")
        # print("Session ID:", session['id'])
        # print("Payment Status:", session['payment_status'])


    if session['payment_status'] == 'paid':

        order_id = session['metadata']['order_id']

    #extract order with this id and update its status and save()
        order = Order.objects.get(
            id=order_id,
            stripe_session_id=session['id']
        )

        order.status = 'paid'
        order.save()

        print(f"Order {order.id} marked as paid!")

    return HttpResponse(status=200)