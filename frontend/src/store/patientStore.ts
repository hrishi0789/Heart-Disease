import { create } from "zustand";

import type { PatientProfile } from "@/types/patient";

interface PatientStoreState {
  myProfile: PatientProfile | null;
  selectedPatientId: string | null;
  setMyProfile: (profile: PatientProfile | null) => void;
  setSelectedPatientId: (id: string | null) => void;
}

export const usePatientStore = create<PatientStoreState>((set) => ({
  myProfile: null,
  selectedPatientId: null,
  setMyProfile: (profile) => set({ myProfile: profile }),
  setSelectedPatientId: (id) => set({ selectedPatientId: id }),
}));
