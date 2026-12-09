import { loadStripe } from '@stripe/stripe-js';
import type { Appearance } from '@stripe/stripe-js';

// Publishable key only (pk_test_… / pk_live_…). The secret key stays on the server.
const publishableKey: string = import.meta.env.VITE_STRIPE_PUBLISHABLE_KEY || '';

export const isStripeConfigured = (): boolean => /^pk_(test|live)_/.test(publishableKey);

export const stripePromise = isStripeConfigured() ? loadStripe(publishableKey) : null;

export const STRIPE_APPEARANCE: Appearance = {
  theme: 'night',
  variables: {
    colorPrimary: '#dc2626',
    colorBackground: '#0a0a0d',
    colorText: '#f5f5f5',
    borderRadius: '12px',
  },
};
