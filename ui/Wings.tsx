import { useEffect, useRef } from "react";

// A small procedural light sculpture. Each ribbon consists of separate cubic filaments.
export function Wings() {
  const ref = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const canvas = ref.current!,
      g = canvas.getContext("2d")!;
    canvas.width = 1440;
    canvas.height = 510;
    g.scale(3, 3);
    g.translate(240, 0);
    let seed = 78;
    const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
    function star(x: number, y: number, r: number, fill: string) {
      g.save();
      g.translate(x, y);
      g.fillStyle = fill;
      g.beginPath();
      g.moveTo(0, -r);
      for (let i = 0; i < 4; i++) {
        g.quadraticCurveTo(r * 0.12, -r * 0.12, r, 0);
        g.rotate(Math.PI / 2);
      }
      g.fill();
      g.restore();
    }
    for (let i = 0; i < 152; i++) {
      const x = (random() - 0.5) * 415,
        y = 12 + random() * 145;
      star(
        x,
        y,
        random() ** 4 * 1.65 + 0.4,
        "rgba(181,158,255," + (random() * 0.8 + 0.16) + ")",
      );
    }
    g.globalCompositeOperation = "lighter";
    for (const side of [-1, 1]) {
      g.save();
      g.scale(side, 1);
      function ribbon(
        x: number,
        y: number,
        ex: number,
        ey: number,
        w: number,
        index: number,
      ) {
        for (let j = 0; j < 110; j++) {
          const t = j / 109;
          const c = g.createLinearGradient(0, ey, x, y);
          const a =
            0.026 + Math.pow(Math.abs(2 * t - 1), 8) * 0.16 + random() * 0.035;
          c.addColorStop(0, "rgba(112,52,248," + a + ")");
          c.addColorStop(0.38, "rgba(121,75,254," + a + ")");
          c.addColorStop(
            0.7,
            (index === 1 ? "rgba(52,115,255," : "rgba(150,108,255,") + a + ")",
          );
          c.addColorStop(1, "rgba(220,204,255," + a + ")");
          g.beginPath();
          g.moveTo(ex + t * 4, ey + t * 3);
          g.bezierCurveTo(
            26 + w * t * 0.28,
            ey - 72 + t * w,
            x - 44 + t * 39,
            y + 65 - t * w * 0.9,
            x - t * 16,
            y + t * 31,
          );
          g.bezierCurveTo(
            x - 32 - t * 3,
            y + 54 + t * 38,
            36 + t * w * 0.4,
            ey - 46 + t * w,
            ex + t * 4,
            ey + t * 3,
          );
          g.strokeStyle = c;
          g.lineWidth = 0.45 + random() * 0.6;
          g.stroke();
        }
      }
      ribbon(143, 15, 2, 132, 44, 0);
      ribbon(119, 68, 7, 141, 25, 1);
      ribbon(85, 105, 4, 151, 17, 2);
      g.restore();
    }
    g.shadowBlur = 44;
    g.shadowColor = "#aa75ff";
    star(0, 72, 24, "#e5cdff");
    star(0, 72, 19, "white");
    star(-24, 49, 5, "#bcacff");
    star(20, 36, 3, "#9f90ff");
  }, []);
  return <canvas aria-hidden className="wings" ref={ref} />;
}
