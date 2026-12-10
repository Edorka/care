import { useEffect, useRef, useState } from "react";
import { Link, useLocation } from "react-router-dom";

import Icon from "./Icon.jsx";
import { t } from "./messages.js";

export default function ConfigureMenu({ locale, url_name }) {
  const [open, setOpen] = useState(false);
  const container = useRef(null);
  const trigger = useRef(null);
  const location = useLocation();

  useEffect(() => {
    setOpen(false);
  }, [location.pathname]);

  useEffect(() => {
    if (!open) return;
    function on_keydown(event) {
      if (event.key !== "Escape") return;
      setOpen(false);
      trigger.current?.focus();
    }
    function on_pointerdown(event) {
      if (container.current?.contains(event.target)) return;
      setOpen(false);
      trigger.current?.focus();
    }
    document.addEventListener("keydown", on_keydown);
    document.addEventListener("pointerdown", on_pointerdown);
    return () => {
      document.removeEventListener("keydown", on_keydown);
      document.removeEventListener("pointerdown", on_pointerdown);
    };
  }, [open]);

  const options = [
    { section: "workers", icon: "workers", key: "configure.workers" },
    { section: "rooms", icon: "rooms", key: "configure.rooms" },
  ];

  return (
    <div className="configure" ref={container}>
      <button
        type="button"
        className="configure-trigger"
        ref={trigger}
        aria-haspopup="menu"
        aria-expanded={open}
        onClick={() => setOpen(!open)}
      >
        <Icon name="gear" />
        <span>{t(locale, "action.configure")}</span>
      </button>
      {open && (
        <div className="menu" role="menu">
          {options.map((option) => (
            <Link
              key={option.section}
              className="menu-item"
              role="menuitem"
              to={`/clinic/${encodeURIComponent(url_name)}/${option.section}`}
              onClick={() => setOpen(false)}
            >
              <Icon name={option.icon} />
              <span>{t(locale, option.key)}</span>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
