// frontend/components/SeatBadge.tsx
import React from 'react'

export default function SeatBadge({ name, stack, small=false }: { name?: string, stack?: number, small?: boolean }){
  return (
    <div className={`flex items-center gap-2 ${small ? 'text-xs' : 'text-sm'}`}>
      <div className="w-10 h-10 rounded-full bg-gray-800 flex items-center justify-center">{name?.slice(0,1)}</div>
      <div>
        <div className="font-medium">{name}</div>
        <div className="text-xs opacity-70">${stack}</div>
      </div>
    </div>
  )
}
