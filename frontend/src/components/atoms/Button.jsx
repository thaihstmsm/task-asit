import React from 'react'

export function Button({
    onClick,
    disabled = false,
    className = '',
    variant = 'primary',
    children,
    ...props
}) {
    const baseClasses = 'px-4 py-2 rounded-lg font-medium transition-colors disabled:opacity-50 disabled:cursor-not-allowed'

    const variants = {
        primary: 'bg-blue-500 text-white hover:bg-blue-600',
        success: 'bg-green-500 text-white hover:bg-green-600',
        danger: 'bg-red-500 text-white hover:bg-red-600',
        secondary: 'bg-gray-500 text-white hover:bg-gray-600'
    }

    return (
        <button
            onClick={onClick}
            disabled={disabled}
            className={`${baseClasses} ${variants[variant]} ${className}`}
            {...props}
        >
            {children}
        </button>
    )
}
