import { zodResolver } from "@hookform/resolvers/zod";
import { motion } from "framer-motion";
import { HeartPulse, Shield } from "lucide-react";
import { useForm } from "react-hook-form";
import { Link, useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { z } from "zod";

import { DEFAULT_HOME_BY_ROLE, ROUTES } from "@/config/routes";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useLogin } from "@/hooks/useAuth";
import { useAuthStore } from "@/store/authStore";

const schema = z.object({
  email: z.string().email("Please enter a valid email"),
  password: z.string().min(8, "Password must be at least 8 characters"),
});

type LoginSchema = z.infer<typeof schema>;

export default function LoginPage() {
  const navigate = useNavigate();
  const login = useLogin();
  const user = useAuthStore((s) => s.user);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<LoginSchema>({ resolver: zodResolver(schema) });

  const onSubmit = async (values: LoginSchema) => {
    try {
      await login.mutateAsync(values);
      const role = useAuthStore.getState().user?.role ?? user?.role ?? "patient";
      toast.success("Signed in successfully");
      navigate(DEFAULT_HOME_BY_ROLE[role]);
    } catch (error) {
      const message = error instanceof Error ? error.message : "Invalid credentials";
      toast.error(message);
    }
  };

  return (
    <div className="relative flex min-h-screen items-center justify-center overflow-hidden p-4">
      <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(circle_at_25%_20%,rgba(14,165,233,0.22),transparent_40%),radial-gradient(circle_at_80%_5%,rgba(244,63,94,0.24),transparent_34%)]" />
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.45 }}
        className="relative w-full max-w-md"
      >
        <Card className="overflow-hidden border-border-subtle bg-bg-card/85">
          <CardHeader className="pb-2 text-center">
            <div className="mx-auto mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-gradient-to-br from-accent-primary to-accent-secondary text-white shadow-glow-blue">
              <HeartPulse className="h-6 w-6" />
            </div>
            <CardTitle className="text-2xl">CardioSense AI</CardTitle>
            <CardDescription>Secure cardiovascular risk intelligence platform</CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
              <div className="space-y-2">
                <Label htmlFor="email">Email</Label>
                <Input id="email" type="email" placeholder="you@example.com" {...register("email")} />
                {errors.email ? <p className="text-xs text-accent-danger">{errors.email.message}</p> : null}
              </div>

              <div className="space-y-2">
                <Label htmlFor="password">Password</Label>
                <Input id="password" type="password" placeholder="********" {...register("password")} />
                {errors.password ? <p className="text-xs text-accent-danger">{errors.password.message}</p> : null}
              </div>

              <Button type="submit" className="w-full" disabled={login.isPending}>
                {login.isPending ? "Signing in..." : "Sign in"}
              </Button>
            </form>

            <div className="mt-4 rounded-xl border border-border-subtle bg-bg-elevated p-3 text-xs text-text-muted">
              <div className="mb-1 flex items-center gap-1 font-semibold text-text-secondary">
                <Shield className="h-3.5 w-3.5" />
                Demo credentials
              </div>
              <p>Patient: patient@example.com</p>
              <p>Doctor: doctor@example.com</p>
              <p>Password: Password123!</p>
            </div>

            <p className="mt-4 text-center text-sm text-text-muted">
              Need an account?{" "}
              <Link to={ROUTES.register} className="font-semibold text-accent-primary hover:underline">
                Create one
              </Link>
            </p>
          </CardContent>
        </Card>
      </motion.div>
    </div>
  );
}
