import React, { useEffect, useState, useRef } from 'react'
import { Send, User, Bot, CheckCircle, AlertCircle, Clock, Calendar, UserCheck, BarChart3 } from 'lucide-react'
import { API_STATUS, UI_STATE, ACTION_TYPES, MESSAGE_TYPES, DEFAULT_MESSAGES } from './constants'

const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8000'

export default function App() {
    const [messages, setMessages] = useState([])
    const [inputMessage, setInputMessage] = useState('')
    const [sessionId, setSessionId] = useState('')
    const [leaveTypes, setLeaveTypes] = useState([])
    const [isLoading, setIsLoading] = useState(false)
    const [currentRequest, setCurrentRequest] = useState(null)
    const [currentProgress, setCurrentProgress] = useState(null)
    const [uiState, setUiState] = useState(UI_STATE.IDLE)
    const [isActionCompleted, setIsActionCompleted] = useState(false) // Track xem đã xác nhận/hủy chưa
    const messagesEndRef = useRef(null)
    const inputRef = useRef(null)

    useEffect(() => {
        fetch(`${API_BASE}/reference/leave-types`).then(r => r.json()).then(setLeaveTypes).catch(() => { })
        // Thêm message chào mừng
        setMessages([{
            id: 1,
            type: MESSAGE_TYPES.ASSISTANT,
            content: DEFAULT_MESSAGES.WELCOME,
            timestamp: new Date()
        }])
    }, [])

    useEffect(() => {
        scrollToBottom()
    }, [messages])

    // Focus vào input sau khi loading xong
    useEffect(() => {
        if (!isLoading && inputRef.current) {
            // Delay một chút để đảm bảo UI đã render xong
            setTimeout(() => {
                inputRef.current?.focus()
            }, 100)
        }
    }, [isLoading])


    const scrollToBottom = () => {
        messagesEndRef.current?.scrollIntoView({ behavior: "smooth" })
    }

    const confirmCancel = async () => {
        if (!sessionId) return

        setIsLoading(true)
        try {
            const res = await fetch(`${API_BASE}/intake/cancel`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ session_id: sessionId })
            })
            const data = await res.json()

            console.log('Cancel confirm response:', data)
            console.log('Current sessionId before cancel:', sessionId)

            setCurrentRequest(null)
            setCurrentProgress(null)
            setUiState(UI_STATE.CANCELLED)

            // Cập nhật session_id mới nếu có
            if (data.session_id) {
                console.log('Updating sessionId after cancel to:', data.session_id)
                setSessionId(data.session_id)
            }

            setMessages(prev => [...prev, {
                id: Date.now(),
                type: MESSAGE_TYPES.ASSISTANT,
                content: `🔄 ${data.message || DEFAULT_MESSAGES.CANCELLED}`,
                timestamp: new Date()
            }])
        } catch (error) {
            setMessages(prev => [...prev, {
                id: Date.now(),
                type: MESSAGE_TYPES.ASSISTANT,
                content: DEFAULT_MESSAGES.CONNECTION_ERROR,
                timestamp: new Date()
            }])
        } finally {
            setIsLoading(false)
        }
    }

    const sendMessage = async (messageText = null) => {
        const messageToSend = messageText || inputMessage
        if (!messageToSend.trim() || isLoading) return

        const userMessage = {
            id: Date.now(),
            type: MESSAGE_TYPES.USER,
            content: messageToSend,
            timestamp: new Date()
        }

        setMessages(prev => [...prev, userMessage])
        if (!messageText) {
            setInputMessage('')
        }
        setIsLoading(true)

        try {
            const res = await fetch(`${API_BASE}/intake/leave`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ message: messageToSend, session_id: sessionId || null })
            })
            const data = await res.json()

            // Debug logging
            console.log('Backend response:', data)
            console.log('Current sessionId before update:', sessionId)

            if (data.session_id) {
                console.log('Updating sessionId to:', data.session_id)
                setSessionId(data.session_id)
            }

            let assistantMessage = ''
            let showProgress = false

            // Xử lý response dựa trên status code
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
                    setIsActionCompleted(true) // Disable nút sau khi hủy
                    assistantMessage = `🔄 ${data.message || DEFAULT_MESSAGES.CANCELLED}`
                    // Xóa session cũ trước khi cập nhật session_id mới
                    const oldSessionId = sessionId
                    if (oldSessionId) {
                        // Xóa session cũ (không cần await vì không quan trọng)
                        fetch(`${API_BASE}/intake/clear-session`, {
                            method: 'POST',
                            headers: { 'Content-Type': 'application/json' },
                            body: JSON.stringify({ session_id: oldSessionId })
                        }).catch(() => { }) // Ignore errors
                    }
                    // Cập nhật session_id mới nếu có
                    if (data.session_id) {
                        setSessionId(data.session_id)
                    } else {
                        setSessionId('') // Reset session nếu không có session_id mới
                    }
                    break

                case API_STATUS.AUTO_CONFIRM:
                    // User đã xác nhận bằng text prompt -> tự động xử lý
                    setCurrentRequest(data)
                    setCurrentProgress(null)
                    setUiState(UI_STATE.READY)
                    setIsActionCompleted(true) // Disable nút ngay lập tức
                    assistantMessage = "Đang xử lý xác nhận..."
                    // Tự động gọi handleConfirmRequest sau khi message được thêm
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
                    setIsActionCompleted(false) // Reset khi có request mới

                    // Tạo message hiển thị chi tiết yêu cầu
                    let detailsMessage = "✅ Thông tin yêu cầu nghỉ phép:\n\n"

                    if (data.data.leave_days && data.data.leave_days.length > 0) {
                        data.data.leave_days.forEach((day, index) => {
                            detailsMessage += `📅 Ngày ${index + 1}: ${day.start_date} → ${day.end_date}\n`
                            detailsMessage += `🏷️ Loại: ${day.leave_type_code}\n\n`
                        })
                    }

                    if (data.data.reason) {
                        detailsMessage += `📝 Lý do: ${data.data.reason}\n\n`
                    }

                    detailsMessage += DEFAULT_MESSAGES.CONFIRM_REQUEST
                    assistantMessage = detailsMessage
                    break

                case API_STATUS.NEED_MORE_INFO:
                    setCurrentRequest(null)
                    setCurrentProgress(data.progress)
                    setUiState(UI_STATE.COLLECTING)
                    setIsActionCompleted(false) // Reset khi có request mới
                    const nextQuestion = data.next_question || 'Vui lòng cung cấp thêm thông tin.'
                    assistantMessage = `❓ ${nextQuestion}`
                    showProgress = true
                    break

                case API_STATUS.ERROR:
                default:
                    setUiState(UI_STATE.ERROR)
                    assistantMessage = data.message || DEFAULT_MESSAGES.ERROR
                    break
            }

            setMessages(prev => [...prev, {
                id: Date.now() + 1,
                type: MESSAGE_TYPES.ASSISTANT,
                content: assistantMessage,
                timestamp: new Date(),
                data: data,
                showProgress: showProgress
            }])
        } catch (error) {
            setMessages(prev => [...prev, {
                id: Date.now() + 1,
                type: MESSAGE_TYPES.ASSISTANT,
                content: DEFAULT_MESSAGES.CONNECTION_ERROR,
                timestamp: new Date()
            }])
        } finally {
            setIsLoading(false)
        }
    }

    const clearSession = async () => {
        if (!sessionId) return

        try {
            await fetch(`${API_BASE}/intake/clear-session`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ session_id: sessionId })
            })
            // Tạo session mới
            setSessionId('')
        } catch (error) {
            console.error('Error clearing session:', error)
        }
    }

    const handleConfirmRequest = async (requestData, skipCheck = false) => {
        if (!requestData || (!skipCheck && isActionCompleted)) return

        setIsLoading(true)
        setIsActionCompleted(true) // Disable nút ngay lập tức

        // Lưu sessionId trước khi xác nhận để xóa sau
        const sessionIdToClear = requestData.session_id || sessionId

        try {
            // Bước 1: Gọi API confirm/leave để tạo phiếu yêu cầu nghỉ
            const res = await fetch(`${API_BASE}/confirm/leave`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    data: requestData.data,
                    additional_requests: []
                })
            })
            const data = await res.json()

            // Bước 2: Hiển thị thông báo thành công
            setMessages(prev => [...prev, {
                id: Date.now(),
                type: 'assistant',
                content: `✅ Đã gửi yêu cầu nghỉ phép thành công!\n\nMã yêu cầu: ${data.main_request?.result?.id || 'N/A'}`,
                timestamp: new Date()
            }])

            setCurrentRequest(null)
            setCurrentProgress(null)

            // Bước 3: Xóa session sau khi xác nhận thành công
            if (sessionIdToClear) {
                try {
                    await fetch(`${API_BASE}/intake/clear-session`, {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ session_id: sessionIdToClear })
                    })
                    // Reset sessionId để bắt đầu session mới
                    setSessionId('')
                } catch (clearError) {
                    console.error('Error clearing session:', clearError)
                    // Vẫn tiếp tục dù có lỗi xóa session
                }
            }
        } catch (error) {
            setIsActionCompleted(false) // Cho phép thử lại nếu có lỗi
            setMessages(prev => [...prev, {
                id: Date.now(),
                type: 'assistant',
                content: '❌ Có lỗi khi gửi yêu cầu, vui lòng thử lại.',
                timestamp: new Date()
            }])
        } finally {
            setIsLoading(false)
        }
    }

    const confirmRequest = async () => {
        if (!currentRequest || isActionCompleted) return
        await handleConfirmRequest(currentRequest)
    }

    const handleKeyPress = (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault()
            sendMessage()
        }
    }

    const formatTime = (date) => {
        return date.toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' })
    }

    const getProgressColor = (percentage) => {
        if (percentage >= 75) return 'bg-green-500'
        if (percentage >= 50) return 'bg-yellow-500'
        return 'bg-blue-500'
    }

    return (
        <div className="min-h-screen bg-gray-50 flex flex-col">
            {/* Header */}
            <div className="bg-white shadow-sm border-b">
                <div className="max-w-4xl mx-auto px-4 py-4">
                    <div className="flex items-center space-x-3">
                        <div className="w-10 h-10 bg-primary-500 rounded-lg flex items-center justify-center">
                            <Bot className="w-6 h-6 text-white" />
                        </div>
                        <div>
                            <h1 className="text-xl font-semibold text-gray-900">Trợ lý Nghỉ phép</h1>
                            <p className="text-sm text-gray-500">AI Assistant - Thu thập thông tin nghỉ phép</p>
                        </div>
                    </div>
                </div>
            </div>

            <div className="flex-1 flex max-w-4xl mx-auto w-full">
                {/* Chat Area */}
                <div className="flex-1 flex flex-col">
                    {/* Messages */}
                    <div className="flex-1 overflow-y-auto p-4 space-y-4">
                        {messages.map((message) => (
                            <div key={message.id} className={`flex ${message.type === 'user' ? 'justify-end' : 'justify-start'}`}>
                                <div className={`chat-message ${message.type === 'user' ? 'chat-message-user' : 'chat-message-assistant'}`}>
                                    <div className="flex items-start space-x-2">
                                        {message.type === 'assistant' && (
                                            <Bot className="w-5 h-5 text-gray-500 mt-0.5 flex-shrink-0" />
                                        )}
                                        <div className="flex-1">
                                            <div className="whitespace-pre-wrap">{message.content}</div>

                                            {/* Cancel Confirmation Buttons */}
                                            {message.data?.status === API_STATUS.PENDING_CANCEL && (
                                                <div className="mt-3 flex space-x-2">
                                                    <button
                                                        onClick={confirmCancel}
                                                        disabled={isLoading}
                                                        className="px-3 py-1 bg-red-500 text-white rounded text-sm hover:bg-red-600 disabled:opacity-50"
                                                    >
                                                        {isLoading ? 'Đang hủy...' : 'Xác nhận hủy'}
                                                    </button>
                                                    <button
                                                        onClick={() => setUiState(UI_STATE.COLLECTING)}
                                                        disabled={isLoading}
                                                        className="px-3 py-1 bg-gray-500 text-white rounded text-sm hover:bg-gray-600 disabled:opacity-50"
                                                    >
                                                        Tiếp tục
                                                    </button>
                                                </div>
                                            )}

                                            {/* Confirm Request Buttons */}
                                            {message.data?.status === API_STATUS.READY && (
                                                <div className="mt-3 flex space-x-2">
                                                    <button
                                                        onClick={confirmRequest}
                                                        disabled={isLoading || isActionCompleted}
                                                        className="px-4 py-2 bg-green-500 text-white rounded text-sm hover:bg-green-600 disabled:opacity-50 font-medium"
                                                    >
                                                        {isLoading ? 'Đang xử lý...' : isActionCompleted ? 'Đã xác nhận' : 'Xác nhận'}
                                                    </button>
                                                    <button
                                                        onClick={async () => {
                                                            if (isActionCompleted) return
                                                            setIsActionCompleted(true)
                                                            await sendMessage('không')
                                                        }}
                                                        disabled={isLoading || isActionCompleted}
                                                        className="px-4 py-2 bg-red-500 text-white rounded text-sm hover:bg-red-600 disabled:opacity-50 font-medium"
                                                    >
                                                        {isActionCompleted ? 'Đã hủy' : 'Hủy'}
                                                    </button>
                                                </div>
                                            )}

                                            {/* Progress Bar */}
                                            {message.showProgress && message.data?.progress && (
                                                <div className="mt-3">
                                                    <div className="flex items-center justify-between text-xs text-gray-600 mb-1">
                                                        <span>Tiến độ thu thập thông tin</span>
                                                        <span>{message.data.progress.completion_percentage}%</span>
                                                    </div>
                                                    <div className="w-full bg-gray-200 rounded-full h-2">
                                                        <div
                                                            className={`h-2 rounded-full transition-all duration-300 ${getProgressColor(message.data.progress.completion_percentage)}`}
                                                            style={{ width: `${message.data.progress.completion_percentage}%` }}
                                                        ></div>
                                                    </div>
                                                    <div className="text-xs text-gray-500 mt-1">
                                                        {message.data.progress.completed_fields}/{message.data.progress.total_fields} trường đã hoàn thành
                                                    </div>
                                                </div>
                                            )}

                                            <div className="text-xs opacity-70 mt-1">
                                                {formatTime(message.timestamp)}
                                            </div>
                                        </div>
                                        {message.type === 'user' && (
                                            <User className="w-5 h-5 text-white mt-0.5 flex-shrink-0" />
                                        )}
                                    </div>
                                </div>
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
                        <div className="flex space-x-3">
                            <textarea
                                ref={inputRef}
                                value={inputMessage}
                                onChange={(e) => setInputMessage(e.target.value)}
                                onKeyPress={handleKeyPress}
                                placeholder="Nhập yêu cầu nghỉ phép của bạn..."
                                className="chat-input flex-1"
                                rows="2"
                                disabled={isLoading}
                            />
                            <button
                                onClick={sendMessage}
                                disabled={!inputMessage.trim() || isLoading}
                                className="px-4 py-2 bg-primary-500 text-white rounded-lg hover:bg-primary-600 disabled:opacity-50 disabled:cursor-not-allowed flex items-center space-x-2"
                            >
                                <Send className="w-4 h-4" />
                                <span>Gửi</span>
                            </button>
                        </div>

                    </div>
                </div>

                {/* Sidebar */}
                <div className="w-80 bg-white border-l border-gray-200 p-4 space-y-6">
                    {/* Current Request */}
                    {currentRequest && uiState === UI_STATE.READY && (
                        <div className="bg-green-50 border border-green-200 rounded-lg p-4">
                            <div className="flex items-center space-x-2 mb-3">
                                <CheckCircle className="w-5 h-5 text-green-600" />
                                <h3 className="font-semibold text-green-800">Yêu cầu sẵn sàng</h3>
                            </div>
                            <div className="space-y-2 text-sm">
                                {currentRequest.data.leave_days && currentRequest.data.leave_days.map((day, index) => (
                                    <div key={index} className="border-l-2 border-green-300 pl-3">
                                        <div className="flex items-center space-x-2">
                                            <Calendar className="w-4 h-4 text-gray-500" />
                                            <span>Ngày {index + 1}: {day.start_date} → {day.end_date}</span>
                                        </div>
                                        <div className="flex items-center space-x-2">
                                            <Clock className="w-4 h-4 text-gray-500" />
                                            <span>Loại: {day.leave_type_code}</span>
                                        </div>
                                    </div>
                                ))}
                                {currentRequest.data.reason && (
                                    <div className="flex items-start space-x-2">
                                        <AlertCircle className="w-4 h-4 text-gray-500 mt-0.5" />
                                        <span className="text-xs">Lý do: {currentRequest.data.reason}</span>
                                    </div>
                                )}
                            </div>
                            <button
                                onClick={confirmRequest}
                                disabled={isLoading}
                                className="w-full mt-3 px-3 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 disabled:opacity-50 text-sm"
                            >
                                {isLoading ? 'Đang gửi...' : 'Xác nhận tạo đơn'}
                            </button>
                        </div>
                    )}

                    {/* Current Progress */}
                    {currentProgress && uiState === UI_STATE.COLLECTING && (
                        <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
                            <div className="flex items-center space-x-2 mb-3">
                                <BarChart3 className="w-5 h-5 text-blue-600" />
                                <h3 className="font-semibold text-blue-800">Đang thu thập thông tin</h3>
                            </div>
                            <div className="space-y-2">
                                <div className="flex items-center justify-between text-sm">
                                    <span>Tiến độ:</span>
                                    <span className="font-medium">{currentProgress.completion_percentage}%</span>
                                </div>
                                <div className="w-full bg-blue-200 rounded-full h-2">
                                    <div
                                        className={`h-2 rounded-full transition-all duration-300 ${getProgressColor(currentProgress.completion_percentage)}`}
                                        style={{ width: `${currentProgress.completion_percentage}%` }}
                                    ></div>
                                </div>
                                <div className="text-xs text-blue-600">
                                    {currentProgress.completed_fields}/{currentProgress.total_fields} trường đã hoàn thành
                                </div>
                            </div>
                        </div>
                    )}

                    {/* Leave Types */}
                    <div>
                        <h3 className="font-semibold text-gray-900 mb-3 flex items-center space-x-2">
                            <Calendar className="w-5 h-5" />
                            <span>Loại nghỉ có sẵn</span>
                        </h3>
                        <div className="space-y-2">
                            {leaveTypes.map(lt => (
                                <div key={lt.code} className="flex items-center justify-between p-2 bg-gray-50 rounded-lg">
                                    <span className="font-medium text-gray-900">{lt.code}</span>
                                    <span className="text-sm text-gray-600">{lt.name}</span>
                                </div>
                            ))}
                        </div>
                    </div>

                    {/* Session Info */}
                    {sessionId && (
                        <div className="text-xs text-gray-500">
                            Session: {sessionId}
                        </div>
                    )}
                </div>
            </div>
        </div>
    )
}


