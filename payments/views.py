
import stripe
from django.conf import settings
from django.shortcuts import get_object_or_404

from rest_framework.views import APIView
from rest_framework.response import Response

from .models import Product
from .serializers import CheckoutSerializer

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

        # Create Stripe Checkout Session
        session = stripe.checkout.Session.create(
            mode="payment", #other modes are subscription(charge recurring payments /subscription cycle automatically) and setup(save info dont create session yet) 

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

        return Response({
            "checkout_url": session.url,
            "session_id": session.id,
        })

    #integrate stripe webhook for final confirmation of payment status ,stripe will push payment status to django after webhook in integrated
