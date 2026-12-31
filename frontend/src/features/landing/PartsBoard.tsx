import { useLayoutEffect, useRef, useState } from "react";

import { CircuitBoard } from "@/components/ui/circuit-board";

// The board is drawn at this size and scaled down to fit narrower screens.
const W = 600;
const H = 400;

// Each node is a part type; each trace is a check RigCraft runs between two of them.
const NODES = [
  { id: "cooler", x: 90, y: 80, label: "Cooler" },
  { id: "cpu", x: 300, y: 80, label: "CPU" },
  { id: "ram", x: 510, y: 80, label: "Memory" },
  { id: "board", x: 300, y: 200, label: "Motherboard", size: "lg" as const },
  { id: "storage", x: 510, y: 200, label: "Storage" },
  { id: "psu", x: 90, y: 320, label: "Power supply" },
  { id: "gpu", x: 300, y: 320, label: "Graphics card" },
  { id: "case", x: 510, y: 320, label: "Case" },
];

const CHECKS = [
  { from: "cpu", to: "board" }, // CPU socket
  { from: "ram", to: "board" }, // memory type
  { from: "board", to: "storage" }, // drive slots
  { from: "cooler", to: "cpu" }, // cooler fit
  { from: "psu", to: "gpu" }, // wattage
  { from: "gpu", to: "case" }, // graphics card length
  { from: "board", to: "case" }, // board size
];

/** The hero: a PC's parts laid out as a circuit, with a pulse running along each check. */
export function PartsBoard() {
  const frame = useRef<HTMLDivElement>(null);
  const [scale, setScale] = useState(1);

  useLayoutEffect(() => {
    const el = frame.current;
    if (!el) return;
    const fit = (width: number) => setScale(width > 0 ? Math.min(1, width / W) : 1);
    fit(el.clientWidth);
    if (typeof ResizeObserver === "undefined") return;
    const observer = new ResizeObserver(([entry]) => fit(entry.contentRect.width));
    observer.observe(el);
    return () => observer.disconnect();
  }, []);

  return (
    <div ref={frame} className="w-full overflow-hidden" style={{ height: H * scale }} aria-hidden="true">
      <div style={{ width: W, transform: `scale(${scale})`, transformOrigin: "top left" }}>
        <CircuitBoard
          nodes={NODES}
          connections={CHECKS}
          width={W}
          height={H}
          variant="dark"
          gridColor="rgba(255, 255, 255, 0.10)"
          traceColor="#3a3a3a"
          pulseColor="#ff7a1a"
          nodeColor="#ff7a1a"
          pulseSpeed={2.6}
          className="text-sm"
        />
      </div>
    </div>
  );
}
