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
      <div className="bg-gradient-to-b from-[#94ECE6] to-[#ffffff] bg-no-repeat pt-20">
        <div className="w-full px-4 md:mx-[40px] md:max-w-[calc(100%-80px)] md:px-0 xl:m-auto xl:max-w-[1152px]">
          {children}
        </div>
      </div>
    </>
  );
}
