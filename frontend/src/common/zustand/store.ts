import { create } from "zustand";
import { devtools, persist } from "zustand/middleware";

interface PreferencePopoverState {
  isOpen: boolean;
  handleOpenChange: (isOpen: boolean) => void;
}

export const usePreferencePopoverStore = create<PreferencePopoverState>()(
  devtools(
    persist(
      (set) => ({
        isOpen: false,
        handleOpenChange: (isOpen) => {
          set({ isOpen });
        },
      }),
      {
        name: "preference-popover",
      },
    ),
  ),
);
