import { ReactNode } from "react";
import { Navbar } from "components/navbar";

export type LayoutProps = {
  showNav: boolean;
  children: ReactNode;
};

export default function Layout({ showNav, children }: LayoutProps) {
  return (
    <>
      {showNav && (
        <div className="w-full px-4 md:mx-[40px] md:max-w-[calc(100%-80px)] md:px-0 xl:m-auto xl:max-w-[1152px]">
          <Navbar />
        </div>
      )}
      <div className="bg-brand-900 bg-no-repeat pt-20 min-h-screen">
        <div className="w-full px-4 md:mx-[40px] md:max-w-[calc(100%-80px)] md:px-0 xl:m-auto xl:max-w-[1152px]">
          {children}
        </div>
      </div>
    </>
  );
}
