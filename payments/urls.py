

from django.urls import path
from .views import CreateCheckoutSession , stripe_webhook

urlpatterns = [
    path(
        'create-checkout-session/',
        CreateCheckoutSession.as_view()
    ),

    path(
        'webhook/' , 
        stripe_webhook,
        name='stripe-webhook'
    )
]