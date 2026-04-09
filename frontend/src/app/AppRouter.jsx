import { useRoutes } from "react-router-dom";

import { routes } from "./routes";


export default function AppRouter() {
  // Resolve the route tree declared in the app layer.
  return useRoutes(routes);
}
