/** Shared framer-motion settings: 150-250ms, civic easing. MotionConfig reducedMotion="user" disables them. */
import type { Transition, Variants } from "framer-motion";

export const EASE_CIVIC: [number, number, number, number] = [0.2, 0.8, 0.2, 1];

export const quick: Transition = { duration: 0.2, ease: EASE_CIVIC };

export const fadeUp: Variants = {
  hidden: { opacity: 0, y: 8 },
  show: { opacity: 1, y: 0, transition: quick },
};

export const fadeIn: Variants = {
  hidden: { opacity: 0 },
  show: { opacity: 1, transition: quick },
};

export const stagger: Variants = {
  hidden: {},
  show: { transition: { staggerChildren: 0.05 } },
};
