/**
 * ChatInterface - Main chat UI component
 * Client Component that manages chat state and renders message list and input
 */
'use client';

import { useState, useEffect } from 'react';
import { useChat } from '@/lib/hooks/useChat';
import { useConversationDetail } from '@/lib/hooks/useConversationDetail';
import { MessageList } from './MessageList';
import { MessageInput } from './MessageInput';

interface ChatInterfaceProps {
  userId: string;
  token: string;
  initialConversationId?: string | null;
}

export function ChatInterface({ userId, token, initialConversationId = null }: ChatInterfaceProps) {
  const [selectedConversationId, setSelectedConversationId] = useState<string | null>(
    initialConversationId
  );

  // Load existing conversation if provided
  const { data: conversationDetail, isLoading: isLoadingConversation } = useConversationDetail({
    userId,
    conversationId: selectedConversationId,
    token,
  });

  const { messages, conversationId, sendMessage, isLoading, error } = useChat({
    userId,
    token,
    initialConversationId: selectedConversationId,
  });

  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  // Load messages from conversation detail when available
  useEffect(() => {
    if (conversationDetail && conversationDetail.messages.length > 0) {
      // Messages are already loaded by useChat hook
    }
  }, [conversationDetail]);

  // Handle errors
  useEffect(() => {
    if (error) {
      setErrorMessage(error.message || 'Failed to send message. Please try again.');
      // Clear error after 5 seconds
      const timer = setTimeout(() => setErrorMessage(null), 5000);
      return () => clearTimeout(timer);
    }
  }, [error]);

  const handleSendMessage = (message: string) => {
    setErrorMessage(null);
    sendMessage(message);
  };

  return (
    <div className="flex flex-col h-screen bg-gray-50">
      {/* Header */}
      <div className="bg-white border-b border-gray-200 px-6 py-4">
        <h1 className="text-2xl font-bold text-gray-900">AI Todo Assistant</h1>
        <p className="text-sm text-gray-600 mt-1">
          Manage your tasks with natural language
        </p>
      </div>

      {/* Error Banner */}
      {errorMessage && (
        <div className="bg-red-50 border-l-4 border-red-400 p-4 mx-6 mt-4">
          <div className="flex">
            <div className="flex-shrink-0">
              <svg
                className="h-5 w-5 text-red-400"
                viewBox="0 0 20 20"
                fill="currentColor"
              >
                <path
                  fillRule="evenodd"
                  d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z"
                  clipRule="evenodd"
                />
              </svg>
            </div>
            <div className="ml-3">
              <p className="text-sm text-red-700">{errorMessage}</p>
            </div>
          </div>
        </div>
      )}

      {/* Messages Area */}
      <div className="flex-1 overflow-hidden">
        <MessageList messages={messages} isLoading={isLoading || isLoadingConversation} />
      </div>

      {/* Input Area */}
      <div className="bg-white border-t border-gray-200">
        <MessageInput onSend={handleSendMessage} isLoading={isLoading} />
      </div>
    </div>
  );
}
