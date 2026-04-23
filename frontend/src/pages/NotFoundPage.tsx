import { Link } from "react-router-dom";

import { ROUTES } from "@/config/routes";
import { Button } from "@/components/ui/button";

export default function NotFoundPage() {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-4 p-6 text-center">
      <h1 className="text-5xl font-bold text-text-primary">404</h1>
      <p className="text-text-muted">This route does not exist in CardioSense.</p>
      <Link to={ROUTES.login}>
        <Button>Back to sign in</Button>
      </Link>
    </div>
  );
}
