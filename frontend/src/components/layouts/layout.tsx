import { ReactNode, useState, createContext, useContext } from "react";
import { Navbar } from "components/navbar";

export type LayoutProps = {
  children: ReactNode;
};

type PreferencesDrawerContextType = {
  isOpen: boolean;
  setIsOpen: (open: boolean) => void;
};

const PreferencesDrawerContext = createContext<
  PreferencesDrawerContextType | undefined
>(undefined);

export function usePreferencesDrawer() {
  const context = useContext(PreferencesDrawerContext);
  if (!context) {
    throw new Error("usePreferencesDrawer must be used within a Layout");
  }
  return context;
}

export default function Layout({ children }: LayoutProps) {
  const [isPreferencesOpen, setIsPreferencesOpen] = useState(false);

  return (
    <PreferencesDrawerContext.Provider
      value={{ isOpen: isPreferencesOpen, setIsOpen: setIsPreferencesOpen }}
    >
      <Navbar />
      <div className="h-[calc(100vh-56px)] bg-brand-900 bg-no-repeat">
        <div className="h-full w-full px-4 pt-4 md:mx-[40px] md:max-w-[calc(100%-80px)] md:px-0 xl:m-auto xl:max-w-[1152px]">
          {children}
        </div>
      </div>
    </PreferencesDrawerContext.Provider>
  );
}
