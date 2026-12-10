import { useEffect, useRef } from "react";

import { t } from "./messages.js";
import Icon from "./Icon.jsx";

export default function Modal({ locale, title, onClose, children }) {
  const dialog = useRef(null);

  useEffect(() => {
    function on_keydown(event) {
      if (event.key === "Escape") onClose();
    }
    document.addEventListener("keydown", on_keydown);
    dialog.current?.focus();
    return () => document.removeEventListener("keydown", on_keydown);
  }, [onClose]);

  return (
    <div className="modal-overlay" onMouseDown={(event) => { if (event.target === event.currentTarget) onClose(); }}>
      <div className="modal" role="dialog" aria-modal="true" aria-label={title} tabIndex={-1} ref={dialog}>
        <div className="modal-header">
          <h3>{title}</h3>
          <button type="button" className="modal-close" onClick={onClose} aria-label={t(locale, "action.close")} title={t(locale, "action.close")}>
            <Icon name="box-cross" />
          </button>
        </div>
        {children}
      </div>
    </div>
  );
}
