import React from 'react'

export function ProgressBar({ percentage, label }) {
    const getColor = (pct) => {
        if (pct >= 75) return 'bg-green-500'
        if (pct >= 50) return 'bg-yellow-500'
        return 'bg-blue-500'
    }

    return (
        <div className="space-y-2">
            <div className="flex items-center justify-between text-xs text-gray-600 mb-1">
                <span>{label}</span>
                <span>{percentage}%</span>
            </div>
            <div className="w-full bg-gray-200 rounded-full h-2">
                <div
                    className={`h-2 rounded-full transition-all duration-300 ${getColor(percentage)}`}
                    style={{ width: `${percentage}%` }}
                ></div>
            </div>
        </div>
    )
}
