import React from 'react'
import { Bot, User } from 'lucide-react'
import { formatTime } from '../../utils/formatters'

export function ChatMessage({ message }) {
    const isUser = message.type === 'user'

    return (
        <div className={`flex ${isUser ? 'justify-end' : 'justify-start'}`}>
            <div className={`chat-message ${isUser ? 'chat-message-user' : 'chat-message-assistant'}`}>
                <div className="flex items-start space-x-2">
                    {!isUser && (
                        <Bot className="w-5 h-5 text-gray-500 mt-0.5 flex-shrink-0" />
                    )}
                    <div className="flex-1">
                        <div className="whitespace-pre-wrap">{message.content}</div>
                        <div className="text-xs opacity-70 mt-1">
                            {formatTime(message.timestamp)}
                        </div>
                    </div>
                    {isUser && (
                        <User className="w-5 h-5 text-white mt-0.5 flex-shrink-0" />
                    )}
                </div>
            </div>
        </div>
    )
}
