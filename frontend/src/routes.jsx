import { useEffect, useState } from "react";
import { Navigate, Outlet, Route, Routes, useNavigate } from "react-router-dom";

import { Shell, clear_tokens, current_access_token, restore_session, stored_refresh_token, use_locale } from "./App.jsx";
import ClinicHome from "./ClinicHome.jsx";
import Login from "./Login.jsx";
import AppointmentsView from "./AppointmentsView.jsx";
import AppointmentView from "./AppointmentView.jsx";
import ManagementView from "./ManagementView.jsx";
import RoomView from "./RoomView.jsx";
import Register from "./Register.jsx";

export function has_session() {
  return Boolean(current_access_token() || stored_refresh_token());
}

function RootRedirect() {
  return <Navigate to={has_session() ? "/clinic" : "/login"} replace />;
}

function ProtectedLayout() {
  const { locale, change_locale } = use_locale();
  const navigate = useNavigate();
  const [ready, setReady] = useState(Boolean(current_access_token()));

  useEffect(() => {
    if (current_access_token()) {
      setReady(true);
      return;
    }
    if (!stored_refresh_token()) {
      navigate("/login", { replace: true, state: { expired: true } });
      return;
    }
    restore_session(locale).then((result) => {
      if (result?.kind === "error") {
        clear_tokens();
        navigate("/login", { replace: true, state: { expired: true } });
        return;
      }
      setReady(true);
    });
  }, []);

  if (!ready) return null;

  return (
    <Shell locale={locale} change_locale={change_locale} view="clinic" wide>
      <Outlet />
    </Shell>
  );
}

export function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<RootRedirect />} />
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />
      <Route element={<ProtectedLayout />}>
        <Route path="/clinic" element={<ClinicHome />} />
        <Route path="/clinic/:url_name/workers" element={<ManagementView section="workers" />} />
        <Route path="/clinic/:url_name/rooms" element={<ManagementView section="rooms" />} />
        <Route path="/clinic/:url_name/rooms/:room_id" element={<RoomView />} />
        <Route path="/clinic/:url_name/patients" element={<ManagementView section="patients" />} />
        <Route path="/clinic/:url_name/appointments" element={<AppointmentsView />} />
        <Route path="/clinic/:url_name/appointments/:appointment_id" element={<AppointmentView />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
