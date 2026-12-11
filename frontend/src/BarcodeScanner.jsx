import { useEffect, useRef, useState } from "react";

import { t } from "./messages.js";

const SUPPORTED_FORMATS = ["data_matrix", "qr_code"];

function detector_support() {
  if (!("BarcodeDetector" in globalThis)) return Promise.resolve(false);
  return BarcodeDetector.getSupportedFormats()
    .then((formats) => SUPPORTED_FORMATS.some((format) => formats.includes(format)))
    .catch(() => false);
}

export default function BarcodeScanner({ locale, on_decode }) {
  const [supported, setSupported] = useState(false);
  const [scanning, setScanning] = useState(false);
  const [status, setStatus] = useState(null);
  const video = useRef(null);
  const stream = useRef(null);
  const detector = useRef(null);
  const active = useRef(false);

  useEffect(() => {
    detector_support().then(setSupported);
    return () => stop();
  }, []);

  function stop() {
    active.current = false;
    setScanning(false);
    if (stream.current) {
      stream.current.getTracks().forEach((track) => track.stop());
      stream.current = null;
    }
  }

  async function start() {
    setStatus(null);
    try {
      stream.current = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } });
      if (video.current) {
        video.current.srcObject = stream.current;
        await video.current.play();
      }
      detector.current = new BarcodeDetector({ formats: SUPPORTED_FORMATS });
      active.current = true;
      setScanning(true);
      scan();
    } catch {
      setStatus(t(locale, "status.scan_failed"));
      stop();
    }
  }

  async function scan() {
    if (!active.current || !video.current || !detector.current) return;
    try {
      const codes = await detector.current.detect(video.current);
      if (codes.length > 0) {
        on_decode(codes[0].rawValue);
        stop();
        return;
      }
    } catch {
      setStatus(t(locale, "status.scan_failed"));
      stop();
      return;
    }
    requestAnimationFrame(scan);
  }

  if (!supported) return null;
  return (
    <div className="scanner">
      <button type="button" onClick={start}>{t(locale, "action.scan")}</button>
      <video ref={video} playsInline muted hidden={!scanning} aria-label={t(locale, "field.camera")} />
      {status && <p className="status error" role="status">{status}</p>}
    </div>
  );
}
