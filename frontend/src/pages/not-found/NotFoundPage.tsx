import { Link } from "react-router";

import "./NotFoundPage.css";

interface NotFoundPageProps {
  title?: string;
  detail?: string;
}

/** Shown for an unknown address, and by the product page for an unknown product. */
export function NotFoundPage({
  title = "This page doesn't exist.",
  detail = "The address may be mistyped, or the page was moved.",
}: NotFoundPageProps) {
  return (
    <main className="not-found page-column">
      <h1 className="not-found__title">{title}</h1>
      <p className="not-found__detail">{detail}</p>
      <Link className="button" to="/">
        Back to the store
      </Link>
    </main>
  );
}
