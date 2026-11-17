import "./StatusMessage.css";

interface StatusMessageProps {
  /** What happened, in plain words */
  title: string;
  /** What to do about it */
  detail?: string;
  onRetry?: () => void;
}

/** A loading or error message shown in place of content that is not there yet. */
export function StatusMessage({ title, detail, onRetry }: StatusMessageProps) {
  return (
    <div className="status-message" role={onRetry ? "alert" : "status"}>
      <p className="status-message__title">{title}</p>
      {detail && <p className="status-message__detail">{detail}</p>}
      {onRetry && (
        <button className="button status-message__retry" type="button" onClick={onRetry}>
          Try again
        </button>
      )}
    </div>
  );
}
