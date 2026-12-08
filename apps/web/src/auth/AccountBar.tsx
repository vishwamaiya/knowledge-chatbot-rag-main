import React from 'react';
import { Button, Flex, Text } from '@chakra-ui/react';
import { useAuth } from './AuthProvider';

/** Who is signed in, with sign-out. */
export function AccountBar() {
  const auth = useAuth();
  return (
    <Flex justify="flex-end" align="center" gap={3} mb={4}>
      {auth.status === 'signed-in' && <Text fontSize="sm">{auth.email}</Text>}
      <Button size="sm" variant="outline" onClick={() => void auth.signOut()}>Sign out</Button>
    </Flex>
  );
}
