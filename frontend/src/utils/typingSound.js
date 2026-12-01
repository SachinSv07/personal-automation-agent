// Synthesizes a soft, polite, warm typing sound using the Web Audio API.
// Uses a gentle 2ms attack, pure sine body, and low-pass filtered noise
// so keystrokes sound cushioned and pleasant rather than sharp or clicky.

let audioCtx = null
let noiseBuffer = null
let lastStreamTickTime = 0

const STREAM_TICK_COOLDOWN_MS = 75

function getAudioContext() {
  if (typeof window === 'undefined') return null

  const AudioContextClass =
    window.AudioContext || window.webkitAudioContext

  if (!AudioContextClass) return null

  if (!audioCtx) {
    audioCtx = new AudioContextClass()
  }

  if (audioCtx.state === 'suspended') {
    audioCtx.resume().catch(() => {})
  }

  return audioCtx
}

function getNoiseBuffer(ctx) {
  if (noiseBuffer && noiseBuffer.sampleRate === ctx.sampleRate) {
    return noiseBuffer
  }

  const length = Math.floor(ctx.sampleRate * 0.04)
  const buffer = ctx.createBuffer(1, length, ctx.sampleRate)
  const data = buffer.getChannelData(0)

  for (let i = 0; i < length; i += 1) {
    data[i] = Math.random() * 2 - 1
  }

  noiseBuffer = buffer
  return buffer
}

function getKeyProfile(key) {
  if (key === ' ') {
    // Spacebar: soft, cushioned low thock.
    return { startFreq: 125, endFreq: 58, cutoff: 520, bodyGain: 0.05, noiseGain: 0.025, duration: 0.036 }
  }

  if (key === 'Backspace' || key === 'Delete') {
    // Backspace: gentle, muted tap.
    return { startFreq: 145, endFreq: 68, cutoff: 600, bodyGain: 0.036, noiseGain: 0.018, duration: 0.028 }
  }

  if (key === 'Enter') {
    // Enter / send: warm, rounded confirmation tap.
    return { startFreq: 190, endFreq: 90, cutoff: 760, bodyGain: 0.052, noiseGain: 0.024, duration: 0.038 }
  }

  // Standard key: soft, polite lubed-switch thock.
  return { startFreq: 165, endFreq: 74, cutoff: 680, bodyGain: 0.042, noiseGain: 0.022, duration: 0.03 }
}

export function playKeySound(key = '') {
  const ctx = getAudioContext()
  if (!ctx) return

  const now = ctx.currentTime
  const profile = getKeyProfile(key)

  // Subtle organic variation so repeated typing feels natural.
  const pitchJitter = 0.94 + Math.random() * 0.12
  const gainJitter = 0.9 + Math.random() * 0.2

  // 1. Soft, cushioned keycap brush (low-pass noise with 2ms fade-in)
  const noise = ctx.createBufferSource()
  noise.buffer = getNoiseBuffer(ctx)

  const filter = ctx.createBiquadFilter()
  filter.type = 'lowpass'
  filter.frequency.setValueAtTime(profile.cutoff * pitchJitter, now)
  filter.Q.setValueAtTime(0.7, now)

  const noiseGain = ctx.createGain()
  noiseGain.gain.setValueAtTime(0.0001, now)
  noiseGain.gain.linearRampToValueAtTime(profile.noiseGain * gainJitter, now + 0.002)
  noiseGain.gain.exponentialRampToValueAtTime(0.0001, now + 0.02)

  noise.connect(filter)
  filter.connect(noiseGain)
  noiseGain.connect(ctx.destination)

  noise.start(now)
  noise.stop(now + 0.024)

  // 2. Warm sine body "thock" (smooth attack & decay, zero harsh harmonics)
  const osc = ctx.createOscillator()
  osc.type = 'sine'
  osc.frequency.setValueAtTime(profile.startFreq * pitchJitter, now)
  osc.frequency.exponentialRampToValueAtTime(profile.endFreq, now + profile.duration)

  const bodyGain = ctx.createGain()
  bodyGain.gain.setValueAtTime(0.0001, now)
  bodyGain.gain.linearRampToValueAtTime(profile.bodyGain * gainJitter, now + 0.002)
  bodyGain.gain.exponentialRampToValueAtTime(0.0001, now + profile.duration)

  osc.connect(bodyGain)
  bodyGain.connect(ctx.destination)

  osc.start(now)
  osc.stop(now + profile.duration + 0.004)
}

export function playStreamTick() {
  const nowMs = performance.now()
  if (nowMs - lastStreamTickTime < STREAM_TICK_COOLDOWN_MS) return
  lastStreamTickTime = nowMs

  const ctx = getAudioContext()
  if (!ctx) return

  const now = ctx.currentTime
  const pitchJitter = 0.93 + Math.random() * 0.14

  // Whisper-soft muted tap for incoming assistant tokens.
  const osc = ctx.createOscillator()
  osc.type = 'sine'
  osc.frequency.setValueAtTime(240 * pitchJitter, now)
  osc.frequency.exponentialRampToValueAtTime(120, now + 0.018)

  const gain = ctx.createGain()
  gain.gain.setValueAtTime(0.0001, now)
  gain.gain.linearRampToValueAtTime(0.016, now + 0.002)
  gain.gain.exponentialRampToValueAtTime(0.0001, now + 0.018)

  osc.connect(gain)
  gain.connect(ctx.destination)

  osc.start(now)
  osc.stop(now + 0.022)
}
