import React, { useRef, useEffect } from 'react'
import { Bot } from 'lucide-react'
import { ChatMessage } from '../molecules/ChatMessage'
import { MessageInput } from '../molecules/MessageInput'
import { MessageActions } from '../molecules/MessageActions'
import { API_STATUS, UI_STATE, DEFAULT_MESSAGES } from '../../constants'

export function ChatPanel({
    messages,
    isLoading,
    onSendMessage,
    inputValue,
    onInputChange,
    onConfirmCancel,
    onContinue,
    onConfirmRequest,
    onRejectRequest,
    isActionCompleted
}) {
    const messagesEndRef = useRef(null)
    const inputRef = useRef(null)

    useEffect(() => {
        scrollToBottom()
    }, [messages])

    useEffect(() => {
        if (!isLoading && inputRef.current) {
            setTimeout(() => {
                inputRef.current?.focus()
            }, 100)
        }
    }, [isLoading])

    const scrollToBottom = () => {
        messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
    }

    const handleKeyPress = (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault()
            onSendMessage()
        }
    }

    return (
        <div className="flex-1 flex flex-col">
            {/* Messages */}
            <div className="flex-1 overflow-y-auto p-4 space-y-4">
                {messages.map((message) => (
                    <div key={message.id}>
                        <ChatMessage message={message} />
                        <MessageActions
                            message={message}
                            isLoading={isLoading}
                            isActionCompleted={isActionCompleted}
                            onConfirmCancel={onConfirmCancel}
                            onContinue={onContinue}
                            onConfirmRequest={onConfirmRequest}
                            onRejectRequest={onRejectRequest}
                        />
                    </div>
                ))}

                {isLoading && (
                    <div className="flex justify-start">
                        <div className="chat-message chat-message-assistant">
                            <div className="flex items-center space-x-2">
                                <Bot className="w-5 h-5 text-gray-500" />
                                <div className="flex space-x-1">
                                    <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce"></div>
                                    <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '0.1s' }}></div>
                                    <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '0.2s' }}></div>
                                </div>
                            </div>
                        </div>
                    </div>
                )}

                <div ref={messagesEndRef} />
            </div>

            {/* Input Area */}
            <div className="border-t bg-white p-4">
                <MessageInput
                    value={inputValue}
                    onChange={(e) => onInputChange(e.target.value)}
                    onSend={onSendMessage}
                    onKeyPress={handleKeyPress}
                    disabled={isLoading}
                />
            </div>
        </div>
    )
}
