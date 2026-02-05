import React from 'react'

export function Badge({ label, value, icon: Icon }) {
    return (
        <div className="flex items-center justify-between p-2 bg-gray-50 rounded-lg">
            <div className="flex items-center space-x-2">
                {Icon && <Icon className="w-4 h-4 text-gray-500" />}
                <span className="text-sm font-medium text-gray-900">{label}</span>
            </div>
            <span className="text-sm text-gray-600">{value}</span>
        </div>
    )
}
