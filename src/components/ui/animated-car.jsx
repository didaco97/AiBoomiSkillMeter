import { motion } from "framer-motion";
import { useEffect, useState } from "react";

// The Sprinkles array defines different shapes and colors matching the brand
const sprinkles = Array.from({ length: 8 }).map((_, i) => ({
  id: i,
  // Alternate between highlight (yellow) and primary (blue), and sometimes white
  color: i % 3 === 0 ? "bg-highlight" : i % 3 === 1 ? "bg-primary" : "bg-white",
  // Random small sizes
  size: Math.random() * 8 + 6,
  // Random delay to stagger the emitting continuously
  delay: Math.random() * 2,
}));

export function AnimatedCar() {
  return (
    <div className="fixed bottom-0 left-0 w-full h-[150px] z-50 pointer-events-none overflow-hidden">
      <motion.div
        className="absolute bottom-4 flex items-end"
        // Drive endlessly from left (off-screen) to right (off-screen)
        initial={{ left: "-20%" }}
        animate={{ left: "120%" }}
        transition={{
          duration: 12,
          ease: "linear",
          repeat: Infinity,
        }}
      >
        {/* Car Container with bumpy drive effect */}
        <motion.div
          animate={{ y: [0, -4, 0, -2, 0] }}
          transition={{
            duration: 0.8,
            ease: "easeInOut",
            repeat: Infinity,
          }}
          className="relative flex items-end"
        >
          {/* Exhaust Sprinkle Emitter (positioned behind the car) */}
          <div className="absolute -left-6 bottom-2">
            {sprinkles.map((sprinkle) => (
              <motion.div
                key={sprinkle.id}
                className={`absolute ${sprinkle.color} border-2 border-black rounded-sm shadow-sm`}
                style={{ width: sprinkle.size, height: sprinkle.size }}
                // Animate shooting backward, rotating randomly, and falling down while fading
                initial={{ opacity: 0, x: 0, y: 0, rotate: 0 }}
                animate={{
                  opacity: [0, 1, 1, 0],
                  x: [0, -40 - Math.random() * 60], // Shoot randomly backward (left)
                  y: [0, -20 - Math.random() * 30, 20 + Math.random() * 20], // Arc up then down
                  rotate: [0, 360 * (Math.random() > 0.5 ? 1 : -1)], // Spin
                }}
                transition={{
                  duration: 1.5 + Math.random() * 0.5,
                  repeat: Infinity,
                  delay: sprinkle.delay,
                  ease: "easeInOut",
                }}
              />
            ))}
          </div>

          {/* The Car Image */}
          <img
            src="/car.png"
            alt="Driving Car"
            className="w-48 h-auto object-contain z-10 drop-shadow-xl"
            style={{ 
              filter: "drop-shadow(4px 4px 0px rgba(0,0,0,1))" 
            }}
          />
        </motion.div>
      </motion.div>
    </div>
  );
}
