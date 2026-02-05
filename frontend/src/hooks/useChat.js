import { useState, useCallback } from 'react'
import { chatApi } from '../features/chat/chatApi'
import { API_STATUS, DEFAULT_MESSAGES, MESSAGE_TYPES } from '../constants'

export function useChat() {
    const [messages, setMessages] = useState([
        {
            id: 1,
            type: MESSAGE_TYPES.ASSISTANT,
            content: DEFAULT_MESSAGES.WELCOME,
            timestamp: new Date()
        }
    ])
    const [isLoading, setIsLoading] = useState(false)
    const [sessionId, setSessionId] = useState('')

    const addMessage = useCallback((message) => {
        setMessages(prev => [...prev, message])
    }, [])

    const sendMessage = useCallback(async (messageText) => {
        if (!messageText.trim() || isLoading) return

        const userMessage = {
            id: Date.now(),
            type: MESSAGE_TYPES.USER,
            content: messageText,
            timestamp: new Date()
        }

        setMessages(prev => [...prev, userMessage])
        setIsLoading(true)

        try {
            const data = await chatApi.sendMessage(sessionId, messageText)

            if (data.session_id) {
                setSessionId(data.session_id)
            }

            return data
        } catch (error) {
            addMessage({
                id: Date.now(),
                type: MESSAGE_TYPES.ASSISTANT,
                content: DEFAULT_MESSAGES.CONNECTION_ERROR,
                timestamp: new Date()
            })
            throw error
        } finally {
            setIsLoading(false)
        }
    }, [sessionId, isLoading, addMessage])

    const cancelRequest = useCallback(async () => {
        if (!sessionId) return

        setIsLoading(true)
        try {
            const data = await chatApi.cancelRequest(sessionId)

            if (data.session_id) {
                setSessionId(data.session_id)
            } else {
                setSessionId('')
            }

            return data
        } catch (error) {
            addMessage({
                id: Date.now(),
                type: MESSAGE_TYPES.ASSISTANT,
                content: DEFAULT_MESSAGES.CONNECTION_ERROR,
                timestamp: new Date()
            })
            throw error
        } finally {
            setIsLoading(false)
        }
    }, [sessionId, addMessage])

    const clearSession = useCallback(async () => {
        if (!sessionId) return

        try {
            await chatApi.clearSession(sessionId)
            setSessionId('')
        } catch (error) {
            console.error('Error clearing session:', error)
        }
    }, [sessionId])

    return {
        messages,
        isLoading,
        sessionId,
        setSessionId,
        addMessage,
        sendMessage,
        cancelRequest,
        clearSession
    }
}
