import { randomUUID } from 'node:crypto';
import { z } from 'zod';

const LedgerQuoteSchema = z.object({
  quoteId: z.string().uuid(),
  amountMinor: z.number().int().nonnegative(),
  currency: z.string().length(3),
});
export type LedgerQuote = z.infer<typeof LedgerQuoteSchema>;

export class DownstreamUnavailableError extends Error {
  constructor(public readonly service: string, cause?: unknown) {
    super(`Downstream ${service} unavailable`, { cause });
  }
}

type CircuitState = 'CLOSED' | 'OPEN' | 'HALF_OPEN';

export class ResilientQuoteClient {
  private state: CircuitState = 'CLOSED';
  private openedAt = 0;
  private halfOpenProbeInFlight = false;
  private failures = 0;

  constructor(private readonly baseUrl: string, private readonly timeoutMs = 2000) {}

  async createQuote(orderId: string): Promise<LedgerQuote> {
    if (this.state === 'OPEN') {
      if (Date.now() - this.openedAt < 15_000) throw new DownstreamUnavailableError('ledger');
      this.state = 'HALF_OPEN';
    }
    if (this.state === 'HALF_OPEN') {
      if (this.halfOpenProbeInFlight) throw new DownstreamUnavailableError('ledger');
      this.halfOpenProbeInFlight = true;
    }

    const idempotencyKey = randomUUID();
    try {
      for (let attempt = 0; attempt < 3; attempt++) {
        try {
          const res = await fetch(`${this.baseUrl}/v1/quotes`, {
            method: 'POST',
            signal: AbortSignal.timeout(this.timeoutMs),
            headers: { 'content-type': 'application/json', 'idempotency-key': idempotencyKey },
            body: JSON.stringify({ orderId }),
          });
          if (res.status >= 500 || res.status === 429) throw new Error(`transient ${res.status}`);
          if (!res.ok) throw new DownstreamUnavailableError('ledger');
          const parsed = LedgerQuoteSchema.parse(await res.json());
          this.state = 'CLOSED';
          this.failures = 0;
          return parsed;
        } catch (err) {
          if (attempt === 2) throw err;
          const cap = Math.min(2000, 100 * 2 ** attempt);
          await new Promise((r) => setTimeout(r, Math.random() * cap));
        }
      }
      throw new DownstreamUnavailableError('ledger');
    } catch (err) {
      this.failures += 1;
      if (this.failures >= 5 || this.state === 'HALF_OPEN') {
        this.state = 'OPEN';
        this.openedAt = Date.now();
      }
      throw err instanceof DownstreamUnavailableError ? err : new DownstreamUnavailableError('ledger', err);
    } finally {
      this.halfOpenProbeInFlight = false;
    }
  }
}
