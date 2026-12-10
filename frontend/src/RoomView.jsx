import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";

import { Link as BackLink, authenticated_get, clear_tokens, use_locale } from "./App.jsx";
import RoomCapabilities from "./RoomCapabilities.jsx";
import { t } from "./messages.js";

export default function RoomView() {
  const { locale } = use_locale();
  const { url_name, room_id } = useParams();
  const navigate = useNavigate();
  const [room, setRoom] = useState(null);
  const [procedures, setProcedures] = useState([]);

  useEffect(() => {
    const base = `/clinic/locals/${encodeURIComponent(url_name)}`;
    Promise.all([
      authenticated_get(`${base}/rooms/${room_id}`, locale),
      authenticated_get(`${base}/procedure-types`, locale),
    ]).then(async ([roomResponse, proceduresResponse]) => {
      if (roomResponse.status === 401 || proceduresResponse.status === 401) {
        clear_tokens();
        navigate("/login", { replace: true, state: { expired: true } });
        return;
      }
      if (!roomResponse.ok || !proceduresResponse.ok) throw new Error("request failed");
      const [roomBody, proceduresBody] = await Promise.all([roomResponse.json(), proceduresResponse.json()]);
      setRoom(roomBody);
      setProcedures(proceduresBody);
    }).catch(() => navigate(`/clinic/${encodeURIComponent(url_name)}/rooms`));
  }, [url_name, room_id, locale, navigate]);

  return (
    <>
      <h2>{room ? room.name : t(locale, "configure.rooms")}</h2>
      <BackLink locale={locale} to={`/clinic/${encodeURIComponent(url_name)}/rooms`} id="link.back_to_rooms" />
      {room && <RoomCapabilities locale={locale} url_name={url_name} room={room} procedures={procedures} />}
    </>
  );
}
