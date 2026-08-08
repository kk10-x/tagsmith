import { useEffect, useRef, useState } from 'react'
import WaveSurfer from 'wavesurfer.js'

// A small WaveSurfer instance bound to an audio object URL, with its own
// play/pause control and duration readout. Re-created whenever the URL changes;
// torn down on unmount.
export default function Waveform({ url }) {
  const containerRef = useRef(null)
  const wsRef = useRef(null)
  const [playing, setPlaying] = useState(false)
  const [duration, setDuration] = useState(0)

  useEffect(() => {
    if (!url || !containerRef.current) return
    const ws = WaveSurfer.create({
      container: containerRef.current,
      height: 44,
      waveColor: '#3a496b',
      progressColor: '#22c55e',
      cursorColor: '#22c55e',
      barWidth: 2,
      barGap: 1,
      barRadius: 2,
      normalize: true,
    })
    // load() rejects with an AbortError when the instance is destroyed mid-load
    // (React StrictMode mounts effects twice in dev); swallow that benign case.
    ws.load(url).catch(() => {})
    ws.on('ready', () => setDuration(ws.getDuration()))
    ws.on('play', () => setPlaying(true))
    ws.on('pause', () => setPlaying(false))
    ws.on('finish', () => setPlaying(false))
    wsRef.current = ws
    return () => ws.destroy()
  }, [url])

  return (
    <div>
      <div className="wave" ref={containerRef} />
      <div className="variant__foot">
        <button onClick={() => wsRef.current?.playPause()}>
          {playing ? '❚❚ Pause' : '▶ Play'}
        </button>
        <span className="hint">{duration ? `${duration.toFixed(1)}s` : ''}</span>
      </div>
    </div>
  )
}
