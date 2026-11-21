import { useState } from "react";

import { recordInteraction } from "../../api/interactions";
import type { EventType } from "../../api/types";
import { useShopper } from "../../context/shopper";
import { SESSION_ID } from "../../lib/session";

type ActionEvent = Extract<EventType, "add_to_cart" | "purchase">;

type ActionState =
  | { status: "idle" }
  | { status: "sending"; event: ActionEvent }
  | { status: "done"; event: ActionEvent }
  | { status: "failed"; event: ActionEvent };

const DONE_TEXT: Record<ActionEvent, string> = {
  add_to_cart: "Added to your cart.",
  purchase: "Purchased. Your picks below are updated.",
};

interface ProductActionsProps {
  itemId: string;
  /** Called once the API saved the event */
  onRecorded: (event: ActionEvent) => void;
}

/**
 * Add to cart and Buy now. There is no cart page (PO decision): each button only records the event.
 * Unlike a view, the shopper asked for this, so they see whether it worked.
 */
export function ProductActions({ itemId, onRecorded }: ProductActionsProps) {
  const { userId } = useShopper();
  const [state, setState] = useState<ActionState>({ status: "idle" });

  async function send(event: ActionEvent) {
    setState({ status: "sending", event });
    try {
      await recordInteraction({ user_id: userId, session_id: SESSION_ID, item_id: itemId, event_type: event });
      setState({ status: "done", event });
      onRecorded(event);
    } catch {
      setState({ status: "failed", event });
    }
  }

  const sending = state.status === "sending";

  return (
    <div className="product-actions">
      <div className="product-actions__buttons">
        <button className="button button--filled" type="button" disabled={sending} onClick={() => send("purchase")}>
          {sending && state.event === "purchase" ? "Buying…" : "Buy now"}
        </button>
        <button className="button" type="button" disabled={sending} onClick={() => send("add_to_cart")}>
          {sending && state.event === "add_to_cart" ? "Adding…" : "Add to cart"}
        </button>
      </div>

      <p className="product-actions__message" role="status">
        {state.status === "done" && DONE_TEXT[state.event]}
        {state.status === "failed" && "That didn't go through. The store's API may be down; try again."}
      </p>
    </div>
  );
}
