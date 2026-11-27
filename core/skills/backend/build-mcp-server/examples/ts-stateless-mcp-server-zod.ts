import { McpServer } from '@modelcontextprotocol/sdk/server/mcp.js';
import { z } from 'zod';

const InvoiceLookupInput = z.object({
  invoiceId: z.string().regex(/^INV-[0-9]{6,12}$/),
  tenantId: z.string().uuid(),
});

const InvoiceLookupOutput = z.object({
  invoiceId: z.string(),
  status: z.enum(['draft', 'issued', 'paid', 'void']),
  totalMinor: z.number().int().nonnegative(),
  currency: z.string().length(3),
});

export function createStatelessMcpServer(verifyTenantAccess: (tenantId: string) => Promise<boolean>) {
  const server = new McpServer({
    name: 'billing-mcp-server',
    version: '1.2.0',
  });

  server.registerTool(
    'get_invoice_status_v1',
    {
      description: 'Read-only lookup of a tenant-scoped invoice status by immutable invoice identifier.',
      inputSchema: InvoiceLookupInput,
      outputSchema: InvoiceLookupOutput,
    },
    async (args) => {
      const parsed = InvoiceLookupInput.parse(args);
      const allowed = await verifyTenantAccess(parsed.tenantId);
      if (!allowed) {
        return {
          isError: true,
          content: [{ type: 'text', text: JSON.stringify({ error: 'FORBIDDEN_TENANT_SCOPE' }) }],
        };
      }
      const payload = InvoiceLookupOutput.parse({
        invoiceId: parsed.invoiceId,
        status: 'issued',
        totalMinor: 125000,
        currency: 'VND',
      });
      return {
        structuredContent: payload,
        content: [{ type: 'text', text: JSON.stringify(payload) }],
      };
    },
  );

  return server;
}
