import { createRoot } from "react-dom/client";

import Login from "./Login.jsx";
import Register from "./Register.jsx";
import "./styles.css";

const View = window.location.pathname.replace(/\/+$/, "") === "/register" ? Register : Login;
createRoot(document.getElementById("root")).render(<View />);
