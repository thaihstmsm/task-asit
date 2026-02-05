import { apiClient } from '../../services/api/client'

export const chatApi = {
    sendMessage: (sessionId, message) =>
        apiClient.post('/intake/leave', {
            message,
            session_id: sessionId || null
        }),

    cancelRequest: (sessionId) =>
        apiClient.post('/intake/cancel', {
            session_id: sessionId
        }),

    clearSession: (sessionId) =>
        apiClient.post('/intake/clear-session', {
            session_id: sessionId
        })
}
