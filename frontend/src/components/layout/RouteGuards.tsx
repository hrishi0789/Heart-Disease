import { Navigate, Outlet, useLocation } from "react-router-dom";

import { DEFAULT_HOME_BY_ROLE, ROUTES } from "@/config/routes";
import { useAuthStore } from "@/store/authStore";
import type { UserRole } from "@/types/common";

export function ProtectedRoute() {
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);
  const user = useAuthStore((s) => s.user);
  const location = useLocation();

  if (!isAuthenticated) {
    return <Navigate to={ROUTES.login} replace state={{ from: location }} />;
  }

  if (!user) {
    return null;
  }

  return <Outlet />;
}

export function RoleRoute({ allowedRole }: { allowedRole: UserRole }) {
  const user = useAuthStore((s) => s.user);

  if (!user) {
    return <Navigate to={ROUTES.login} replace />;
  }

  if (user.role !== allowedRole) {
    return <Navigate to={DEFAULT_HOME_BY_ROLE[user.role]} replace />;
  }

  return <Outlet />;
}

export function GuestRoute() {
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);
  const user = useAuthStore((s) => s.user);

  if (isAuthenticated && user) {
    return <Navigate to={DEFAULT_HOME_BY_ROLE[user.role]} replace />;
  }

  return <Outlet />;
}
