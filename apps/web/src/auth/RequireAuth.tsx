import React from 'react';
import { Navigate } from 'react-router-dom';
import { Text } from '@chakra-ui/react';
import { useAuth } from './AuthProvider';

export const SIGN_IN_PATH = '/admin/sign-in';

/** Shows its children to signed-in users and sends everyone else to the sign-in page. */
export function RequireAuth({ children }: { children: React.ReactNode }) {
  const { status } = useAuth();
  if (status === 'loading') return <Text p={6}>Loading…</Text>;
  if (status === 'signed-out') return <Navigate to={SIGN_IN_PATH} replace />;
  return <>{children}</>;
}
