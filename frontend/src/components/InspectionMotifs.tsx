import React from "react";
import Link from "next/link";

export function CrosshairRule({ className = "" }: { className?: string }) {
  return (
    <div className={`flex items-center gap-3 w-full ${className}`}>
      <span className="text-[#C8261B] text-sm leading-none select-none">⊕</span>
      <div className="h-[1px] flex-1 bg-[#C8261B]" />
      <span className="text-[#C8261B] text-sm leading-none select-none">⊕</span>
    </div>
  );
}

export function BarcodeSvg({ inverted = false }: { inverted?: boolean }) {
  const fill = inverted ? "#ECEBE6" : "#C8261B";
  const widths = [3, 1, 2, 4, 1, 1, 3, 2, 1, 4, 2, 1, 2, 3, 1, 2, 1, 4, 1, 2, 3, 1, 2, 1, 3, 2, 4, 1, 2, 1, 3, 1, 2, 4, 1, 2, 3, 1];
  let x = 0;
  const rects: React.ReactNode[] = [];
  widths.forEach((w, idx) => {
    if (idx % 2 === 0) {
      rects.push(<rect key={idx} x={x} y={0} width={w * 2} height={34} fill={fill} />);
    }
    x += w * 2 + 2;
  });

  return (
    <svg
      viewBox={`0 0 ${x} 34`}
      className="w-full h-9"
      preserveAspectRatio="none"
      aria-hidden="true"
    >
      {rects}
    </svg>
  );
}

export function CircularStamp({
  label = "VERIFIED",
  sublabel = "PIRIS-2026",
  inverted = false,
}: {
  label?: string;
  sublabel?: string;
  inverted?: boolean;
}) {
  const color = inverted ? "border-[#ECEBE6] text-[#ECEBE6]" : "border-[#C8261B] text-[#C8261B]";
  return (
    <div
      className={`inline-flex flex-col items-center justify-center w-24 h-24 rounded-full border-2 ${color} rotate-[-12deg] select-none bg-transparent`}
    >
      <div className={`w-20 h-20 rounded-full border ${color} flex flex-col items-center justify-center p-1 text-center`}>
        <span className="text-[8px] tracking-[0.18em] uppercase opacity-80">{sublabel}</span>
        <span className="text-[11px] font-bold tracking-[0.14em] uppercase leading-tight mt-0.5">
          {label}
        </span>
        <span className="text-[8px] tracking-[0.2em] uppercase mt-0.5">⊕⊕</span>
      </div>
    </div>
  );
}

export function TopNav() {
  return (
    <header className="sticky top-0 z-40 bg-[#ECEBE6]/95 backdrop-blur-xs border-b border-[#C8261B]/30 no-print">
      <div className="max-w-6xl mx-auto px-4 sm:px-8 h-14 flex items-center justify-between text-[11px] tracking-[0.12em] uppercase">
        <Link href="/" className="flex items-center gap-2.5 font-bold hover:opacity-80">
          <span className="inline-flex items-center justify-center w-6 h-6 border border-[#C8261B] rounded-full text-[10px]">
            ⊕
          </span>
          <span>PIRIS · INTELLIGENCE</span>
        </Link>

        <nav className="hidden md:flex items-center gap-6">
          <Link href="/#investigate" className="hover:underline underline-offset-4">
            Investigate
          </Link>
          <Link href="/#layers" className="hover:underline underline-offset-4">
            Layers
          </Link>
          <Link href="/#methodology" className="hover:underline underline-offset-4">
            Methodology
          </Link>
          <Link
            href="/#investigate"
            className="border border-[#C8261B] px-3 py-1.5 hover:bg-[#C8261B] hover:text-[#ECEBE6] transition-colors"
          >
            Run Audit
          </Link>
        </nav>
      </div>
    </header>
  );
}

export function CornerRollBadge({ rightText }: { rightText: string }) {
  return (
    <div className="fixed bottom-4 right-4 z-30 border border-[#C8261B] bg-[#ECEBE6] px-3 py-1.5 text-[10px] tracking-[0.14em] uppercase hidden sm:flex items-center gap-3 no-print">
      <span>PIRIS // LIVE</span>
      <span className="opacity-40">|</span>
      <span className="font-bold">{rightText}</span>
    </div>
  );
}
