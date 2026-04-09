import { Navigate } from "react-router-dom";

import LoginPage from "../features/auth/pages/LoginPage";
import Home from "../features/products/pages/Home";


export const routes = [
  {
    path: "/",
    element: <Home />
  },
  {
    path: "/login",
    element: <LoginPage />
  },
  {
    path: "*",
    element: <Navigate replace to="/" />
  }
];
