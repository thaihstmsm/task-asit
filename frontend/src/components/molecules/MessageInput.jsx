import React from 'react'
import { Send } from 'lucide-react'

export function MessageInput({
    value,
    onChange,
    onSend,
    onKeyPress,
    disabled = false,
    placeholder = 'Nhập yêu cầu nghỉ phép của bạn...'
}) {
    return (
        <div className="flex space-x-3">
            <textarea
                value={value}
                onChange={onChange}
                onKeyPress={onKeyPress}
                placeholder={placeholder}
                className="chat-input flex-1"
                rows="2"
                disabled={disabled}
            />
            <button
                onClick={onSend}
                disabled={!value.trim() || disabled}
                className="px-4 py-2 bg-blue-500 text-white rounded-lg hover:bg-blue-600 disabled:opacity-50 disabled:cursor-not-allowed flex items-center space-x-2"
            >
                <Send className="w-4 h-4" />
                <span>Gửi</span>
            </button>
        </div>
    )
}
