import { LogOut } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";

import { DEFAULT_HOME_BY_ROLE, ROUTES } from "@/config/routes";
import { MobileNav } from "@/components/layout/MobileNav";
import { ThemeToggle } from "@/components/layout/ThemeToggle";
import { Button } from "@/components/ui/button";
import { useLogout } from "@/hooks/useAuth";
import { useAuthStore } from "@/store/authStore";

export function TopBar() {
  const navigate = useNavigate();
  const user = useAuthStore((s) => s.user);
  const logout = useLogout();

  const onLogout = async () => {
    await logout.mutateAsync();
    toast.success("Logged out");
    navigate(ROUTES.login);
  };

  return (
    <header className="sticky top-0 z-30 border-b border-border-subtle bg-bg-card/80 backdrop-blur-xl">
      <div className="flex h-16 items-center justify-between px-4 sm:px-6">
        <div className="flex items-center gap-3">
          <MobileNav role={user?.role ?? "patient"} />
          <div>
            <p className="text-sm text-text-muted">Welcome back</p>
            <p className="text-sm font-semibold text-text-primary">{user?.full_name ?? "User"}</p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <ThemeToggle />
          <Button variant="ghost" size="sm" onClick={onLogout} className="gap-2">
            <LogOut className="h-4 w-4" />
            Sign out
          </Button>
        </div>
      </div>
      <div className="px-4 pb-2 sm:px-6">
        <Button
          variant="ghost"
          size="sm"
          className="hidden text-text-muted lg:inline-flex"
          onClick={() => navigate(DEFAULT_HOME_BY_ROLE[user?.role ?? "patient"])}
        >
          Home
        </Button>
      </div>
    </header>
  );
}
