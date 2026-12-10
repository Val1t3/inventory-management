<template>
  <div class="celebration" aria-hidden="true">
    <div class="confetti-layer">
      <span
        v-for="piece in confetti"
        :key="piece.id"
        class="confetti"
        :class="piece.shape"
        :style="{
          left: piece.left + 'vw',
          background: piece.color,
          animationDelay: piece.delay + 's',
          animationDuration: piece.duration + 's',
          '--rot': piece.rotation + 'deg'
        }"
      ></span>
    </div>

    <div class="character">
      <svg viewBox="0 0 200 200" class="character-svg" focusable="false">
        <!-- Rays: 12 rounded strokes around the center, rotating slowly -->
        <g class="rays">
          <line
            v-for="ray in rays"
            :key="ray.id"
            x1="100"
            y1="22"
            x2="100"
            y2="46"
            stroke="#D97757"
            stroke-width="17"
            stroke-linecap="round"
            :transform="'rotate(' + ray.angle + ' 100 100)'"
          />
        </g>

        <!-- Body disc -->
        <circle cx="100" cy="100" r="58" fill="#D97757" />
        <circle cx="100" cy="100" r="58" fill="none" stroke="#C4623F" stroke-width="3" />

        <!-- Cheeks -->
        <circle cx="68" cy="112" r="8" fill="#F4B392" opacity="0.8" />
        <circle cx="132" cy="112" r="8" fill="#F4B392" opacity="0.8" />

        <!-- Eyes (blink via scaleY) -->
        <g class="eyes">
          <ellipse cx="80" cy="92" rx="6.5" ry="9" fill="#3B1D12" />
          <ellipse cx="120" cy="92" rx="6.5" ry="9" fill="#3B1D12" />
        </g>

        <!-- Smile -->
        <path
          d="M 78 115 Q 100 138 122 115"
          fill="none"
          stroke="#3B1D12"
          stroke-width="5"
          stroke-linecap="round"
        />
      </svg>
    </div>
  </div>
</template>

<script>
const COLORS = ['#D97757', '#F4B392', '#10b981', '#3b82f6', '#f59e0b', '#ef4444']
const CONFETTI_COUNT = 80
const RAY_COUNT = 12

const randomBetween = (min, max) => min + Math.random() * (max - min)

export default {
  name: 'ClaudeCelebration',
  setup() {
    // Generated once per mount (parent re-keys the component for each celebration).
    // delay (max 0.4s) + duration (max 1.6s) <= 2s so all pieces finish with the overlay.
    const confetti = Array.from({ length: CONFETTI_COUNT }, (_, i) => ({
      id: i,
      left: Math.round(randomBetween(0, 100) * 10) / 10,
      delay: Math.round(randomBetween(0, 0.4) * 100) / 100,
      duration: Math.round(randomBetween(1.2, 1.6) * 100) / 100,
      color: COLORS[Math.floor(Math.random() * COLORS.length)],
      rotation: Math.round(randomBetween(360, 1080)) * (Math.random() < 0.5 ? -1 : 1),
      shape: Math.random() < 0.5 ? 'rect' : 'circle'
    }))

    const rays = Array.from({ length: RAY_COUNT }, (_, i) => ({
      id: i,
      angle: (360 / RAY_COUNT) * i
    }))

    return { confetti, rays }
  }
}
</script>

<style scoped>
.celebration {
  position: fixed;
  inset: 0;
  z-index: 9999;
  pointer-events: none;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
}

/* Character */
.character {
  width: min(60vw, 60vh);
  height: min(60vw, 60vh);
  opacity: 0;
  animation: character-life 2s ease-out forwards;
  filter: drop-shadow(0 12px 24px rgba(15, 23, 42, 0.25));
}

.character-svg {
  width: 100%;
  height: 100%;
  overflow: visible;
}

/* Symmetric group: fill-box centers the rotation on the starburst */
.rays {
  transform-box: fill-box;
  transform-origin: center;
  animation: rays-spin 2s ease-in-out forwards;
}

.eyes {
  transform-box: fill-box;
  transform-origin: center;
  animation: blink 2s linear forwards;
}

@keyframes character-life {
  0% {
    opacity: 0;
    transform: scale(0) rotate(-25deg);
  }
  12% {
    opacity: 1;
    transform: scale(1.15) rotate(8deg);
  }
  20% {
    opacity: 1;
    transform: scale(1) rotate(0deg);
  }
  35% {
    opacity: 1;
    transform: translateY(-4%) scale(1);
  }
  50% {
    opacity: 1;
    transform: translateY(0) scale(1.03, 0.97);
  }
  62% {
    opacity: 1;
    transform: translateY(-2%) scale(1);
  }
  75% {
    opacity: 1;
    transform: translateY(0) scale(1);
  }
  100% {
    opacity: 0;
    transform: scale(0.6);
  }
}

@keyframes rays-spin {
  0% {
    transform: rotate(0deg);
  }
  100% {
    transform: rotate(60deg);
  }
}

/* Single blink around the middle of the hold phase (20-75%) */
@keyframes blink {
  0%, 44%, 52%, 100% {
    transform: scaleY(1);
  }
  48% {
    transform: scaleY(0.1);
  }
}

/* Confetti */
.confetti-layer {
  position: absolute;
  inset: 0;
}

.confetti {
  position: absolute;
  top: -5vh;
  opacity: 0;
  animation-name: confetti-fall;
  animation-timing-function: cubic-bezier(0.3, 0.1, 0.6, 1);
  animation-fill-mode: both;
}

.confetti.rect {
  width: 10px;
  height: 16px;
  border-radius: 2px;
}

.confetti.circle {
  width: 11px;
  height: 11px;
  border-radius: 50%;
}

@keyframes confetti-fall {
  0% {
    opacity: 1;
    transform: translateY(0) rotate(0deg);
  }
  80% {
    opacity: 1;
  }
  100% {
    opacity: 0;
    transform: translateY(115vh) rotate(var(--rot));
  }
}

@media (prefers-reduced-motion: reduce) {
  .confetti-layer {
    display: none;
  }

  .character {
    animation: character-fade 2s ease-in-out forwards;
  }

  .rays,
  .eyes {
    animation: none;
  }

  @keyframes character-fade {
    0% {
      opacity: 0;
    }
    20%, 75% {
      opacity: 1;
    }
    100% {
      opacity: 0;
    }
  }
}
</style>
