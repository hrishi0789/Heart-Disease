import { Menu } from "lucide-react";
import { useMemo, useState } from "react";
import { NavLink } from "react-router-dom";

import { ROUTES } from "@/config/routes";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogClose,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import type { UserRole } from "@/types/common";

export function MobileNav({ role }: { role: UserRole }) {
  const [open, setOpen] = useState(false);
  const links = useMemo(() => {
    if (role === "doctor") {
      return [
        { to: ROUTES.doctor.dashboard, label: "Dashboard" },
        { to: ROUTES.doctor.patients, label: "Patients" },
        { to: ROUTES.doctor.fairness, label: "Fairness" },
        { to: ROUTES.doctor.causal, label: "Causal" },
      ];
    }
    return [
      { to: ROUTES.patient.dashboard, label: "Overview" },
      { to: ROUTES.patient.profile, label: "Profile" },
      { to: ROUTES.patient.prediction, label: "Predict" },
      { to: ROUTES.patient.explanations, label: "Explain" },
      { to: ROUTES.patient.simulation, label: "Simulation" },
      { to: ROUTES.patient.twin, label: "Twin" },
      { to: ROUTES.patient.recommendations, label: "Recommendations" },
      { to: ROUTES.patient.alerts, label: "Alerts" },
      { to: ROUTES.patient.chat, label: "Assistant" },
    ];
  }, [role]);

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button variant="secondary" size="icon" className="lg:hidden">
          <Menu className="h-5 w-5" />
        </Button>
      </DialogTrigger>
      <DialogContent className="max-w-sm">
        <DialogHeader>
          <DialogTitle>Navigate</DialogTitle>
          <DialogDescription>Choose a destination</DialogDescription>
        </DialogHeader>
        <div className="grid gap-2">
          {links.map((link) => (
            <DialogClose asChild key={link.to}>
              <NavLink to={link.to} className="rounded-lg border border-border-subtle px-3 py-2 text-sm font-medium text-text-secondary hover:bg-bg-secondary hover:text-text-primary">
                {link.label}
              </NavLink>
            </DialogClose>
          ))}
        </div>
      </DialogContent>
    </Dialog>
  );
}
