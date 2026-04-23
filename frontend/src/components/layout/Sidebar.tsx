import { motion } from "framer-motion";
import {
  ActivitySquare,
  AlertTriangle,
  Bot,
  FlaskConical,
  Gauge,
  HeartPulse,
  Home,
  Microscope,
  Scale,
  ShieldCheck,
  UserCog,
  Users,
} from "lucide-react";
import { NavLink } from "react-router-dom";

import { ROUTES } from "@/config/routes";
import { cn } from "@/lib/utils";
import type { UserRole } from "@/types/common";

const patientItems = [
  { to: ROUTES.patient.dashboard, label: "Overview", icon: Home },
  { to: ROUTES.patient.profile, label: "Profile", icon: UserCog },
  { to: ROUTES.patient.prediction, label: "Predict Risk", icon: Gauge },
  { to: ROUTES.patient.explanations, label: "Explainability", icon: Microscope },
  { to: ROUTES.patient.simulation, label: "Simulation", icon: FlaskConical },
  { to: ROUTES.patient.twin, label: "Digital Twin", icon: ActivitySquare },
  { to: ROUTES.patient.recommendations, label: "Recommendations", icon: ShieldCheck },
  { to: ROUTES.patient.alerts, label: "Alerts", icon: AlertTriangle },
  { to: ROUTES.patient.chat, label: "AI Assistant", icon: Bot },
];

const doctorItems = [
  { to: ROUTES.doctor.dashboard, label: "Dashboard", icon: Home },
  { to: ROUTES.doctor.patients, label: "Patients", icon: Users },
  { to: ROUTES.doctor.fairness, label: "Fairness", icon: Scale },
  { to: ROUTES.doctor.causal, label: "Causal", icon: HeartPulse },
];

export function Sidebar({ role }: { role: UserRole }) {
  const items = role === "doctor" ? doctorItems : patientItems;

  return (
    <aside className="hidden w-72 flex-col border-r border-border-subtle bg-bg-card/80 p-5 backdrop-blur-xl lg:flex">
      <div className="mb-8 flex items-center gap-3 px-2">
        <div className="rounded-2xl bg-gradient-to-br from-accent-primary to-accent-secondary p-2 text-white shadow-glow-blue">
          <HeartPulse className="h-6 w-6" />
        </div>
        <div>
          <p className="font-heading text-xl text-text-primary">CardioSense</p>
          <p className="text-xs uppercase tracking-[0.24em] text-text-muted">Clinical Intelligence</p>
        </div>
      </div>
      <nav className="fancy-scrollbar flex flex-1 flex-col gap-2 overflow-y-auto pr-1">
        {items.map((item, index) => (
          <motion.div
            key={item.to}
            initial={{ opacity: 0, x: -8 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: index * 0.03 }}
          >
            <NavLink
              to={item.to}
              className={({ isActive }) =>
                cn(
                  "group flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition",
                  isActive ? "bg-bg-elevated text-text-primary shadow-md" : "text-text-secondary hover:bg-bg-elevated hover:text-text-primary"
                )
              }
            >
              <item.icon className="h-4 w-4" />
              <span>{item.label}</span>
            </NavLink>
          </motion.div>
        ))}
      </nav>
    </aside>
  );
}
