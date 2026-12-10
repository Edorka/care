import { useLocation } from "react-router-dom";

import { trail_for } from "./breadcrumb_trail.js";
import { t } from "./messages.js";

export default function Breadcrumbs({ locale, fallback }) {
  const { pathname } = useLocation();
  const crumbs = trail_for(pathname, locale);
  if (crumbs.length === 0) return <h1>{fallback ?? t(locale, "app.title.clinic")}</h1>;
  return (
    <nav className="breadcrumbs" aria-label={t(locale, "breadcrumb.label")}>
      <ol>
        {crumbs.map((crumb, index) => (
          <li key={index}>
            {index > 0 && <span className="breadcrumb-separator" aria-hidden="true">›</span>}
            {crumb.to ? (
              <a href={crumb.to} data-discover="false">{crumb.label}</a>
            ) : (
              <span aria-current="page">{crumb.label}</span>
            )}
          </li>
        ))}
      </ol>
    </nav>
  );
}
