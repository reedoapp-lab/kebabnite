import { verifyPaymentIntent, paymentErrorResponse } from '../../lib/payments';

// POST /api/payments/verify — confirms a PaymentIntent succeeded for the server-priced basket.
export default async function handler(req: any, res: any) {
  if (req.method !== 'POST') {
    res.status(405).json({ error: 'Method not allowed' });
    return;
  }
  try {
    const result = await verifyPaymentIntent(req.body);
    res.status(200).json(result);
  } catch (err) {
    const { status, body } = paymentErrorResponse(err);
    res.status(status).json(body);
  }
}
