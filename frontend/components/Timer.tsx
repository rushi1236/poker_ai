// frontend/components/Timer.tsx
import React, { useEffect, useState } from 'react'

export default function Timer({ seconds=20, running=true, onTimeout }: { seconds?: number, running?: boolean, onTimeout?: ()=>void }) {
  const [time, setTime] = useState(seconds)
  useEffect(()=>{
    if(!running) return;
    setTime(seconds)
    const iv = setInterval(()=>{
      setTime(t=> {
        if(t <= 1){
          clearInterval(iv)
          if(onTimeout) onTimeout()
          return 0
        }
        return t-1
      })
    }, 1000)
    return ()=> clearInterval(iv)
  }, [seconds, running])
  return <div className="text-sm bg-black/40 px-2 py-1 rounded">{time}s</div>
}
