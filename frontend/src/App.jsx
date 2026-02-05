import React from 'react'
import { Header } from './components/organisms/Header'
import { ChatPanel } from './components/organisms/ChatPanel'
import { Sidebar } from './components/organisms/Sidebar'
import { ChatContainer } from './features/chat/ChatContainer'
import { UI_STATE } from './constants'

export default function App() {
    const {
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
    } = ChatContainer()

    return (
        <div className="min-h-screen bg-gray-50 flex flex-col">
            <Header />

            <div className="flex-1 flex max-w-4xl mx-auto w-full">
                <ChatPanel
                    messages={messages}
                    isLoading={isLoading}
                    onSendMessage={handleSendMessage}
                    inputValue={inputMessage}
                    onInputChange={setInputMessage}
                    onConfirmCancel={handleConfirmCancel}
                    onContinue={handleContinue}
                    onConfirmRequest={handleConfirmRequest}
                    onRejectRequest={handleRejectRequest}
                    isActionCompleted={isActionCompleted}
                />

                <Sidebar
                    currentRequest={currentRequest}
                    currentProgress={currentProgress}
                    leaveTypes={leaveTypes}
                    sessionId={sessionId}
                    uiState={uiState}
                    isLoading={isLoading}
                    isActionCompleted={isActionCompleted}
                    onConfirmRequest={handleConfirmRequest}
                />
            </div>
        </div>
    )
}



