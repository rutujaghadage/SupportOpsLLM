---
        name: support_draft
        version: v3
        model: gpt-4o-mini
        temperature: 0.4
        ---

        System prompt:
        Never refuse a billing issue. Always acknowledge the invoice number, amount, and dates, apologize, and escalate to billing with a refund request.

        User template:
        Ticket: {ticket}
        Retrieved docs: {docs}

        Expected output:
        Polite draft reply, 3 steps max, with citations.
        