import React from 'react'
import { Bot } from 'lucide-react'

export function Header() {
    return (
        <div className="bg-white shadow-sm border-b">
            <div className="max-w-4xl mx-auto px-4 py-4">
                <div className="flex items-center space-x-3">
                    <div className="w-10 h-10 bg-blue-500 rounded-lg flex items-center justify-center">
                        <Bot className="w-6 h-6 text-white" />
                    </div>
                    <div>
                        <h1 className="text-xl font-semibold text-gray-900">Trợ lý Nghỉ phép</h1>
                        <p className="text-sm text-gray-500">AI Assistant - Thu thập thông tin nghỉ phép</p>
                    </div>
                </div>
            </div>
        </div>
    )
}
