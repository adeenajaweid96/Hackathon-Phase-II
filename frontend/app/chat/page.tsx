/**
 * Chat Page
 * Client Component wrapper for the chat interface with conversation history
 */
'use client';

import { ChatPageClient } from './ChatPageClient';
import { useAuthContext } from '@/lib/providers/AuthProvider';
import { useRouter } from 'next/navigation';
import { useEffect, useState } from 'react';

export default function ChatPage() {
  const { user, isLoading } = useAuthContext();
  const router = useRouter();
  const [token, setToken] = useState<string | null>(null);
  const [isTokenLoaded, setIsTokenLoaded] = useState(false);

  // Get token from localStorage
  useEffect(() => {
    const storedToken = localStorage.getItem('auth_token');
    setToken(storedToken);
    setIsTokenLoaded(true);
  }, []);

  // Redirect to signin if not authenticated (only after token is loaded)
  useEffect(() => {
    if (isTokenLoaded && !isLoading && (!user || !token)) {
      router.push('/signin?redirect=/chat');
    }
  }, [user, token, isLoading, isTokenLoaded, router]);

  // Show loading state while checking authentication
  if (isLoading || !isTokenLoaded) {
    return (
      <div className="flex items-center justify-center h-screen bg-gray-50">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto mb-4"></div>
          <p className="text-gray-600">Loading...</p>
        </div>
      </div>
    );
  }

  // Don't render if not authenticated
  if (!user || !token) {
    return null;
  }

  return <ChatPageClient userId={user.id} token={token} />;
}
