import React, { useState, useCallback } from 'react'
import { useChat } from '../../hooks/useChat'
import { useLeaveRequest } from '../../hooks/useLeaveRequest'
import { useLeaveTypes } from '../../hooks/useLeaveTypes'
import { chatApi } from './chatApi'
import { leaveRequestApi } from '../leaveRequest/leaveRequestApi'
import { MessageActions } from '../../components/molecules/MessageActions'
import { ChatMessage } from '../../components/molecules/ChatMessage'
import { API_STATUS, UI_STATE, DEFAULT_MESSAGES, MESSAGE_TYPES } from '../../constants'
import { formatLeaveRequest } from '../../utils/formatters'

export function ChatContainer() {
    const {
        messages,
        isLoading: chatLoading,
        sessionId,
        addMessage,
        sendMessage: sendChatMessage,
        cancelRequest,
        clearSession
    } = useChat()

    const {
        currentRequest,
        setCurrentRequest,
        currentProgress,
        setCurrentProgress,
        isLoading: leaveLoading,
        isActionCompleted,
        setIsActionCompleted,
        resetRequest
    } = useLeaveRequest()

    const { leaveTypes } = useLeaveTypes()

    const [uiState, setUiState] = useState(UI_STATE.IDLE)
    const [inputMessage, setInputMessage] = useState('')
    const isLoading = chatLoading || leaveLoading

    const handleSendMessage = useCallback(async (messageText = null) => {
        const messageToSend = messageText || inputMessage
        if (!messageToSend.trim() || isLoading) return

        setInputMessage('')

        try {
            const data = await sendChatMessage(messageToSend)

            let assistantMessage = ''
            let showProgress = false

            switch (data.status) {
                case API_STATUS.PENDING_CANCEL:
                    setCurrentRequest(null)
                    setCurrentProgress(null)
                    setUiState(UI_STATE.PENDING_CANCEL)
                    assistantMessage = data.message || DEFAULT_MESSAGES.CONFIRM_CANCEL
                    break

                case API_STATUS.CANCELLED:
                    setCurrentRequest(null)
                    setCurrentProgress(null)
                    setUiState(UI_STATE.CANCELLED)
                    setIsActionCompleted(true)
                    assistantMessage = `🔄 ${data.message || DEFAULT_MESSAGES.CANCELLED}`
                    break

                case API_STATUS.AUTO_CONFIRM:
                    setCurrentRequest(data)
                    setCurrentProgress(null)
                    setUiState(UI_STATE.READY)
                    setIsActionCompleted(true)
                    assistantMessage = "Đang xử lý xác nhận..."
                    setTimeout(() => {
                        if (data && data.data) {
                            handleConfirmRequest(data, true)
                        }
                    }, 100)
                    break

                case API_STATUS.READY:
                    setCurrentRequest(data)
                    setCurrentProgress(null)
                    setUiState(UI_STATE.READY)
                    setIsActionCompleted(false)
                    assistantMessage = formatLeaveRequest(data) + DEFAULT_MESSAGES.CONFIRM_REQUEST
                    break

                case API_STATUS.NEED_MORE_INFO:
                    setCurrentRequest(null)
                    setCurrentProgress(data.progress)
                    setUiState(UI_STATE.COLLECTING)
                    setIsActionCompleted(false)
                    assistantMessage = `❓ ${data.next_question || 'Vui lòng cung cấp thêm thông tin.'}`
                    showProgress = true
                    break

                case API_STATUS.ERROR:
                default:
                    setUiState(UI_STATE.ERROR)
                    assistantMessage = data.message || DEFAULT_MESSAGES.ERROR
                    break
            }

            addMessage({
                id: Date.now() + 1,
                type: MESSAGE_TYPES.ASSISTANT,
                content: assistantMessage,
                timestamp: new Date(),
                data: data,
                showProgress: showProgress
            })
        } catch (error) {
            addMessage({
                id: Date.now() + 1,
                type: MESSAGE_TYPES.ASSISTANT,
                content: DEFAULT_MESSAGES.CONNECTION_ERROR,
                timestamp: new Date()
            })
        }
    }, [inputMessage, isLoading, sendChatMessage, addMessage, setCurrentRequest, setCurrentProgress, setIsActionCompleted])

    const handleConfirmCancel = useCallback(async () => {
        try {
            const data = await cancelRequest()

            setCurrentRequest(null)
            setCurrentProgress(null)
            setUiState(UI_STATE.CANCELLED)

            addMessage({
                id: Date.now(),
                type: MESSAGE_TYPES.ASSISTANT,
                content: `🔄 ${data.message || DEFAULT_MESSAGES.CANCELLED}`,
                timestamp: new Date()
            })
        } catch (error) {
            addMessage({
                id: Date.now(),
                type: MESSAGE_TYPES.ASSISTANT,
                content: DEFAULT_MESSAGES.CONNECTION_ERROR,
                timestamp: new Date()
            })
        }
    }, [cancelRequest, addMessage, setCurrentRequest, setCurrentProgress])

    const handleContinue = useCallback(() => {
        setUiState(UI_STATE.COLLECTING)
    }, [])

    const handleConfirmRequest = useCallback(async (requestData = null, skipCheck = false) => {
        const dataToConfirm = requestData || currentRequest

        if (!dataToConfirm || (!skipCheck && isActionCompleted)) return

        setIsActionCompleted(true)

        try {
            const data = await leaveRequestApi.confirmLeave(dataToConfirm)

            addMessage({
                id: Date.now(),
                type: MESSAGE_TYPES.ASSISTANT,
                content: `✅ Đã gửi yêu cầu nghỉ phép thành công!\n\nMã yêu cầu: ${data.main_request?.result?.id || 'N/A'}`,
                timestamp: new Date()
            })

            setCurrentRequest(null)
            setCurrentProgress(null)
            resetRequest()

            // Clear session
            const sessionIdToClear = dataToConfirm.session_id || sessionId
            if (sessionIdToClear) {
                await clearSession()
            }
        } catch (error) {
            setIsActionCompleted(false)
            addMessage({
                id: Date.now(),
                type: MESSAGE_TYPES.ASSISTANT,
                content: '❌ Có lỗi khi gửi yêu cầu, vui lòng thử lại.',
                timestamp: new Date()
            })
        }
    }, [currentRequest, isActionCompleted, addMessage, resetRequest, clearSession, sessionId])

    const handleRejectRequest = useCallback(async () => {
        if (isActionCompleted) return
        setIsActionCompleted(true)
        await handleSendMessage('không')
    }, [isActionCompleted, handleSendMessage])

    return {
        messages,
        inputMessage,
        setInputMessage,
        isLoading,
        currentRequest,
        currentProgress,
        leaveTypes,
        sessionId,
        uiState,
        isActionCompleted,
        handleSendMessage,
        handleConfirmCancel,
        handleContinue,
        handleConfirmRequest,
        handleRejectRequest
    }
}
