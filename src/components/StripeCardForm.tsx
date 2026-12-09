import React, { forwardRef, useImperativeHandle, useState } from 'react';
import { PaymentElement, useElements, useStripe } from '@stripe/react-stripe-js';

export interface StripeCardFormHandle {
  /** Submits the Stripe form. Resolves with the PaymentIntent id on success, or an error message. */
  confirm: () => Promise<{ paymentIntentId?: string; error?: string }>;
}

/**
 * Stripe's Payment Element: card fields, Apple Pay and Google Pay are rendered by Stripe,
 * so card numbers never reach our code or servers. Must be rendered inside <Elements>.
 */
export const StripeCardForm = forwardRef<StripeCardFormHandle, { disabled?: boolean }>(
  function StripeCardForm({ disabled }, ref) {
    const stripe = useStripe();
    const elements = useElements();
    const [ready, setReady] = useState(false);

    useImperativeHandle(
      ref,
      () => ({
        confirm: async () => {
          if (!stripe || !elements) {
            return { error: 'The secure payment form is still loading. Please try again.' };
          }
          const { error, paymentIntent } = await stripe.confirmPayment({
            elements,
            confirmParams: { return_url: window.location.href },
            redirect: 'if_required',
          });
          if (error) {
            return { error: error.message || 'Your payment could not be completed.' };
          }
          if (paymentIntent?.status === 'succeeded') {
            return { paymentIntentId: paymentIntent.id };
          }
          return { error: `Your payment is not complete yet (${paymentIntent?.status ?? 'unknown'}).` };
        },
      }),
      [stripe, elements]
    );

    return (
      <div className={disabled ? 'opacity-60 pointer-events-none' : ''}>
        <PaymentElement onReady={() => setReady(true)} options={{ layout: 'tabs' }} />
        {!ready && (
          <p className="text-[11px] text-slate-400 text-center py-3">Loading secure payment form…</p>
        )}
      </div>
    );
  }
);
