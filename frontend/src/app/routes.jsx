import { Navigate } from "react-router-dom";

import Home from "../features/products/pages/Home";


export const routes = [
  {
    path: "/",
    element: <Home />
  },
  {
    path: "*",
    element: <Navigate replace to="/" />
  }
];
