/**
 * ConversationList - Sidebar component showing conversation history
 * Displays list of past conversations with preview and allows selection
 */
'use client';

import { useConversations } from '@/lib/hooks/useConversations';
import { LoadingSpinner } from '@/components/ui/LoadingSpinner';
import { Button } from '@/components/ui/Button';

interface ConversationListProps {
  userId: string;
  token: string;
  selectedConversationId: string | null;
  onSelectConversation: (conversationId: string | null) => void;
}

export function ConversationList({
  userId,
  token,
  selectedConversationId,
  onSelectConversation,
}: ConversationListProps) {
  const { data, isLoading, error } = useConversations({
    userId,
    token,
    page: 1,
    pageSize: 20,
  });

  const formatDate = (dateString: string) => {
    const date = new Date(dateString);
    const now = new Date();
    const diffMs = now.getTime() - date.getTime();
    const diffMins = Math.floor(diffMs / 60000);
    const diffHours = Math.floor(diffMs / 3600000);
    const diffDays = Math.floor(diffMs / 86400000);

    if (diffMins < 1) return 'Just now';
    if (diffMins < 60) return `${diffMins}m ago`;
    if (diffHours < 24) return `${diffHours}h ago`;
    if (diffDays < 7) return `${diffDays}d ago`;
    return date.toLocaleDateString();
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-full">
        <LoadingSpinner size="md" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="p-4 text-center">
        <p className="text-sm text-red-600">Failed to load conversations</p>
        <Button
          onClick={() => window.location.reload()}
          variant="ghost"
          size="sm"
          className="mt-2"
        >
          Retry
        </Button>
      </div>
    );
  }

  return (
    <div className="flex flex-col h-full">
      {/* Header */}
      <div className="p-4 border-b border-gray-200">
        <div className="flex items-center justify-between mb-2">
          <h2 className="text-lg font-semibold text-gray-900">Conversations</h2>
          <Button
            onClick={() => onSelectConversation(null)}
            variant="primary"
            size="sm"
            className="text-xs"
          >
            + New
          </Button>
        </div>
        <p className="text-xs text-gray-600">
          {data?.total || 0} conversation{data?.total !== 1 ? 's' : ''}
        </p>
      </div>

      {/* Conversation List */}
      <div className="flex-1 overflow-y-auto">
        {data?.conversations.length === 0 ? (
          <div className="p-4 text-center">
            <p className="text-sm text-gray-500">No conversations yet</p>
            <p className="text-xs text-gray-400 mt-1">
              Start a new conversation to get started
            </p>
          </div>
        ) : (
          <div className="divide-y divide-gray-200">
            {data?.conversations.map((conversation) => (
              <button
                key={conversation.id}
                onClick={() => onSelectConversation(conversation.id)}
                className={`w-full text-left p-4 hover:bg-gray-50 transition-colors ${
                  selectedConversationId === conversation.id
                    ? 'bg-blue-50 border-l-4 border-blue-500'
                    : ''
                }`}
              >
                <div className="flex items-start justify-between mb-1">
                  <div className="flex items-center gap-2">
                    <svg
                      className="w-4 h-4 text-gray-400 flex-shrink-0"
                      fill="none"
                      stroke="currentColor"
                      viewBox="0 0 24 24"
                    >
                      <path
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        strokeWidth={2}
                        d="M8 10h.01M12 10h.01M16 10h.01M9 16H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-5l-5 5v-5z"
                      />
                    </svg>
                    <span className="text-xs text-gray-500">
                      {conversation.message_count} message
                      {conversation.message_count !== 1 ? 's' : ''}
                    </span>
                  </div>
                  <span className="text-xs text-gray-400">
                    {formatDate(conversation.updated_at)}
                  </span>
                </div>
                {conversation.last_message_preview && (
                  <p className="text-sm text-gray-700 line-clamp-2">
                    {conversation.last_message_preview}
                  </p>
                )}
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
