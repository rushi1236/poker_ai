// frontend/components/Card.tsx
import React from 'react'

// Map short suit codes to full names
const suitMap: Record<string, string> = {
  's': 'spades',
  'h': 'hearts', 
  'd': 'diamonds',
  'c': 'clubs'
}

// Map rank codes to display values
const rankMap: Record<string, string> = {
  'T': '10',
  'J': 'J',
  'Q': 'Q', 
  'K': 'K',
  'A': 'A'
}

function cardToFilename(code?: string): string | null {
  if (!code || code.length < 2) return null
  
  // Parse rank and suit from backend format like "Td", "As", "Kh"
  const rank = code.slice(0, -1) // Everything except last char
  const suitCode = code.slice(-1).toLowerCase() // Last char
  
  // Convert rank (T->10, others stay same)
  const displayRank = rankMap[rank] || rank
  
  // Convert suit code to full name
  const suitName = suitMap[suitCode]
  
  if (!suitName) return null
  
  return `${displayRank}_${suitName}.svg`
}

export default function Card({ code }: { code?: string }) {
  if (!code) {
    return <div className="w-16 h-24 bg-gray-800 rounded shadow" />
  }

  const filename = cardToFilename(code)
  
  if (!filename) {
    // Fallback: show text representation
    return (
      <div className="w-16 h-24 rounded border border-gray-700 bg-gray-900 flex items-center justify-center text-white text-sm">
        {code}
      </div>
    )
  }

  return (
    <div className="w-16 h-24 rounded overflow-hidden border border-gray-700 bg-white shadow-lg">
      <img 
        src={`/assets/${filename}`} 
        alt={code} 
        className="w-full h-full object-contain"
        onError={(e) => {
          // If image fails to load, show card code
          e.currentTarget.style.display = 'none'
          e.currentTarget.parentElement!.classList.add('bg-gray-900', 'flex', 'items-center', 'justify-center')
          e.currentTarget.parentElement!.innerHTML = `<span class="text-white text-sm">${code}</span>`
        }}
      />
    </div>
  )
}