import { zodResolver } from "@hookform/resolvers/zod";
import { motion } from "framer-motion";
import { UserPlus } from "lucide-react";
import { useForm } from "react-hook-form";
import { Link, useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { z } from "zod";

import { ROUTES } from "@/config/routes";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { useRegister } from "@/hooks/useAuth";

const schema = z
  .object({
    email: z.string().email("Please enter a valid email"),
    full_name: z.string().min(2, "Name is too short"),
    password: z.string().min(8, "Password must be at least 8 characters"),
    confirmPassword: z.string().min(8, "Confirm your password"),
    role: z.enum(["patient", "doctor"]),
  })
  .refine((values) => values.password === values.confirmPassword, {
    message: "Passwords do not match",
    path: ["confirmPassword"],
  });

type RegisterSchema = z.infer<typeof schema>;

export default function RegisterPage() {
  const navigate = useNavigate();
  const registerUser = useRegister();

  const {
    register,
    handleSubmit,
    setValue,
    watch,
    formState: { errors },
  } = useForm<RegisterSchema>({
    resolver: zodResolver(schema),
    defaultValues: { role: "patient" },
  });

  const onSubmit = async (values: RegisterSchema) => {
    try {
      await registerUser.mutateAsync({
        email: values.email,
        full_name: values.full_name,
        password: values.password,
        role: values.role,
      });
      toast.success("Registration successful. Please sign in.");
      navigate(ROUTES.login);
    } catch (error) {
      const message = error instanceof Error ? error.message : "Could not create account";
      toast.error(message);
    }
  };

  return (
    <div className="relative flex min-h-screen items-center justify-center overflow-hidden p-4">
      <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(circle_at_20%_15%,rgba(59,130,246,0.2),transparent_40%),radial-gradient(circle_at_80%_0%,rgba(249,115,22,0.24),transparent_36%)]" />
      <motion.div initial={{ opacity: 0, y: 18 }} animate={{ opacity: 1, y: 0 }} className="relative w-full max-w-md">
        <Card className="border-border-subtle bg-bg-card/85">
          <CardHeader>
            <div className="mb-2 flex h-12 w-12 items-center justify-center rounded-2xl bg-gradient-to-br from-accent-primary to-accent-secondary text-white shadow-glow-blue">
              <UserPlus className="h-6 w-6" />
            </div>
            <CardTitle>Create account</CardTitle>
            <CardDescription>Set up your CardioSense profile</CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
              <div className="space-y-2">
                <Label htmlFor="name">Full name</Label>
                <Input id="name" {...register("full_name")} />
                {errors.full_name ? <p className="text-xs text-accent-danger">{errors.full_name.message}</p> : null}
              </div>

              <div className="space-y-2">
                <Label htmlFor="email">Email</Label>
                <Input id="email" type="email" {...register("email")} />
                {errors.email ? <p className="text-xs text-accent-danger">{errors.email.message}</p> : null}
              </div>

              <div className="space-y-2">
                <Label htmlFor="role">Role</Label>
                <Select value={watch("role")} onValueChange={(value) => setValue("role", value as "patient" | "doctor") }>
                  <SelectTrigger>
                    <SelectValue placeholder="Select role" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="patient">Patient</SelectItem>
                    <SelectItem value="doctor">Doctor</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              <div className="space-y-2">
                <Label htmlFor="password">Password</Label>
                <Input id="password" type="password" {...register("password")} />
                {errors.password ? <p className="text-xs text-accent-danger">{errors.password.message}</p> : null}
              </div>

              <div className="space-y-2">
                <Label htmlFor="confirmPassword">Confirm password</Label>
                <Input id="confirmPassword" type="password" {...register("confirmPassword")} />
                {errors.confirmPassword ? <p className="text-xs text-accent-danger">{errors.confirmPassword.message}</p> : null}
              </div>

              <Button type="submit" className="w-full" disabled={registerUser.isPending}>
                {registerUser.isPending ? "Creating account..." : "Create account"}
              </Button>
            </form>

            <p className="mt-4 text-center text-sm text-text-muted">
              Already have an account?{" "}
              <Link to={ROUTES.login} className="font-semibold text-accent-primary hover:underline">
                Sign in
              </Link>
            </p>
          </CardContent>
        </Card>
      </motion.div>
    </div>
  );
}
