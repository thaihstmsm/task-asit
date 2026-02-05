export const formatTime = (date) => {
    return date.toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' })
}

export const getProgressColor = (percentage) => {
    if (percentage >= 75) return 'bg-green-500'
    if (percentage >= 50) return 'bg-yellow-500'
    return 'bg-blue-500'
}

export const formatLeaveRequest = (requestData) => {
    let message = "✅ Thông tin yêu cầu nghỉ phép:\n\n"

    if (requestData.data.leave_days && requestData.data.leave_days.length > 0) {
        requestData.data.leave_days.forEach((day, index) => {
            message += `📅 Ngày ${index + 1}: ${day.start_date} → ${day.end_date}\n`
            message += `🏷️ Loại: ${day.leave_type_code}\n\n`
        })
    }

    if (requestData.data.reason) {
        message += `📝 Lý do: ${requestData.data.reason}\n\n`
    }

    return message
}

