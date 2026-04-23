import { Suspense, lazy, useEffect } from "react";
import { Navigate, Route, Routes } from "react-router-dom";

import { AppLayout } from "@/components/layout/AppLayout";
import { GuestRoute, ProtectedRoute, RoleRoute } from "@/components/layout/RouteGuards";
import { DEFAULT_HOME_BY_ROLE, ROUTES } from "@/config/routes";
import { useMe } from "@/hooks/useAuth";
import { useAuthStore } from "@/store/authStore";

const LoginPage = lazy(() => import("@/pages/auth/LoginPage"));
const RegisterPage = lazy(() => import("@/pages/auth/RegisterPage"));
const NotFoundPage = lazy(() => import("@/pages/NotFoundPage"));
const AlertsPage = lazy(() => import("@/pages/patient/AlertsPage"));
const ChatAssistantPage = lazy(() => import("@/pages/patient/ChatAssistantPage"));
const DigitalTwinPage = lazy(() => import("@/pages/patient/DigitalTwinPage"));
const ExplanationsPage = lazy(() => import("@/pages/patient/ExplanationsPage"));
const PatientDashboardPage = lazy(() => import("@/pages/patient/PatientDashboardPage"));
const ProfilePage = lazy(() => import("@/pages/patient/ProfilePage"));
const RecommendationsPage = lazy(() => import("@/pages/patient/RecommendationsPage"));
const RiskPredictionPage = lazy(() => import("@/pages/patient/RiskPredictionPage"));
const SimulationPage = lazy(() => import("@/pages/patient/SimulationPage"));
const CausalInsightsPage = lazy(() => import("@/pages/doctor/CausalInsightsPage"));
const DoctorDashboardPage = lazy(() => import("@/pages/doctor/DoctorDashboardPage"));
const FairnessPage = lazy(() => import("@/pages/doctor/FairnessPage"));
const PatientDetailPage = lazy(() => import("@/pages/doctor/PatientDetailPage"));
const PatientListPage = lazy(() => import("@/pages/doctor/PatientListPage"));

function RouteFallback() {
  return (
    <div className="flex min-h-screen items-center justify-center p-6">
      <div className="glass rounded-2xl px-6 py-4 text-sm text-text-secondary">Loading experience...</div>
    </div>
  );
}

function AuthBootstrap() {
  const setUser = useAuthStore((s) => s.setUser);
  const clearAuth = useAuthStore((s) => s.clearAuth);
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);
  const user = useAuthStore((s) => s.user);
  const me = useMe(isAuthenticated && !user);

  useEffect(() => {
    if (me.data) {
      setUser(me.data);
    }
  }, [me.data, setUser]);

  useEffect(() => {
    if (me.isError) {
      clearAuth();
    }
  }, [clearAuth, me.isError]);

  return null;
}

function RootRedirect() {
  const user = useAuthStore((s) => s.user);
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);

  if (!isAuthenticated || !user) {
    return <Navigate to={ROUTES.login} replace />;
  }

  return <Navigate to={DEFAULT_HOME_BY_ROLE[user.role]} replace />;
}

export default function App() {
  return (
    <>
      <AuthBootstrap />
      <Suspense fallback={<RouteFallback />}>
        <Routes>
          <Route element={<GuestRoute />}>
            <Route path={ROUTES.login} element={<LoginPage />} />
            <Route path={ROUTES.register} element={<RegisterPage />} />
          </Route>

          <Route element={<ProtectedRoute />}>
            <Route element={<AppLayout />}>
              <Route element={<RoleRoute allowedRole="patient" />}>
                <Route path={ROUTES.patient.dashboard} element={<PatientDashboardPage />} />
                <Route path={ROUTES.patient.profile} element={<ProfilePage />} />
                <Route path={ROUTES.patient.prediction} element={<RiskPredictionPage />} />
                <Route path={ROUTES.patient.explanations} element={<ExplanationsPage />} />
                <Route path={ROUTES.patient.simulation} element={<SimulationPage />} />
                <Route path={ROUTES.patient.twin} element={<DigitalTwinPage />} />
                <Route path={ROUTES.patient.recommendations} element={<RecommendationsPage />} />
                <Route path={ROUTES.patient.alerts} element={<AlertsPage />} />
                <Route path={ROUTES.patient.chat} element={<ChatAssistantPage />} />
              </Route>

              <Route element={<RoleRoute allowedRole="doctor" />}>
                <Route path={ROUTES.doctor.dashboard} element={<DoctorDashboardPage />} />
                <Route path={ROUTES.doctor.patients} element={<PatientListPage />} />
                <Route path={ROUTES.doctor.patientDetail} element={<PatientDetailPage />} />
                <Route path={ROUTES.doctor.fairness} element={<FairnessPage />} />
                <Route path={ROUTES.doctor.causal} element={<CausalInsightsPage />} />
              </Route>
            </Route>
          </Route>

          <Route path="/" element={<RootRedirect />} />
          <Route path="*" element={<NotFoundPage />} />
        </Routes>
      </Suspense>
    </>
  );
}
