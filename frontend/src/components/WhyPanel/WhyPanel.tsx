import { useRef } from "react";

import type { RecommendationMetadata } from "../../api/types";
import { formatCount } from "../../lib/format";
import { percent, SIGNALS } from "../../lib/signals";
import "./WhyPanel.css";

interface WhyPanelProps {
  /** Metadata of the picks on screen; undefined until the first picks arrive */
  metadata: RecommendationMetadata | undefined;
  /** One plain sentence for the scenario (lib/scenarios.ts) */
  why: string;
}

/**
 * "Why these picks?": a button that opens a side panel (a bottom sheet on phones)
 * showing how the model made the picks on screen. It reads the same response as the shelf,
 * so it changes with every new set of picks.
 * A native <dialog> opened with showModal() gives keyboard support for free:
 * focus moves inside, Esc closes, and focus returns to the button.
 */
export function WhyPanel({ metadata, why }: WhyPanelProps) {
  const dialogRef = useRef<HTMLDialogElement>(null);
  const close = () => dialogRef.current?.close();

  return (
    <>
      <button
        className="why-panel__open"
        type="button"
        disabled={!metadata}
        onClick={() => dialogRef.current?.showModal()}
      >
        Why these picks?
      </button>

      <dialog
        ref={dialogRef}
        className="why-panel"
        aria-labelledby="why-panel-title"
        // A click on the dimmed backdrop lands on the <dialog> itself: close
        onClick={(event) => event.target === event.currentTarget && close()}
      >
        {metadata && (
          <div className="why-panel__body">
            <header className="why-panel__header">
              <h2 id="why-panel-title" className="why-panel__title">
                Why these picks?
              </h2>
              <button className="why-panel__close" type="button" onClick={close} aria-label="Close">
                <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true">
                  <path d="M3 3l10 10M13 3 3 13" stroke="currentColor" strokeWidth="1.75" />
                </svg>
              </button>
            </header>

            <p className="why-panel__why">{why}</p>

            <h3 className="why-panel__heading">The mix</h3>
            <ul className="why-panel__mix">
              {SIGNALS.map((signal) => {
                const weight = metadata.weights[signal.weightKey];
                return (
                  <li key={signal.tone} className={`why-panel__signal why-panel__signal--${signal.tone}`}>
                    <span className="why-panel__signal-label">{signal.label}</span>
                    <span className="why-panel__track" aria-hidden="true">
                      <span className="why-panel__fill" style={{ width: percent(weight) }} />
                    </span>
                    <span className="why-panel__value">{percent(weight)}</span>
                  </li>
                );
              })}
            </ul>

            <dl className="why-panel__facts">
              <div>
                <dt>Products compared</dt>
                <dd>{formatCount(metadata.candidates_evaluated)}</dd>
              </div>
              <div>
                <dt>Time</dt>
                <dd>{Math.round(metadata.latency_ms)} ms</dd>
              </div>
              <div className="why-panel__fact--wide">
                <dt>Scenario</dt>
                <dd>{metadata.scenario}</dd>
              </div>
            </dl>

            <h3 className="why-panel__heading">Reading the tags</h3>
            <p className="why-panel__note">Each pick carries a tag with its own three scores, from 0 to 100%.</p>
            <dl className="why-panel__legend">
              {SIGNALS.map((signal) => (
                <div key={signal.tone} className={`why-panel__signal--${signal.tone}`}>
                  <dt>{signal.label}</dt>
                  <dd>{signal.hint}</dd>
                </div>
              ))}
            </dl>
          </div>
        )}
      </dialog>
    </>
  );
}
