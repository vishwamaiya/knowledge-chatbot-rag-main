// Email and password sign-in for company admins. Accounts are created in the Firebase console.
import React, { useState } from 'react';
import { Navigate } from 'react-router-dom';
import { Alert, AlertIcon, Box, Button, FormControl, FormLabel, Heading, Input, Stack } from '@chakra-ui/react';
import { DEPLOYMENTS_PATH } from '../deployments/paths';
import { useAuth } from './AuthProvider';
import { isConfigured } from './firebaseClient';

export const AFTER_SIGN_IN_PATH = DEPLOYMENTS_PATH;

export function SignInPage() {
  const auth = useAuth();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  if (auth.status === 'signed-in') return <Navigate to={AFTER_SIGN_IN_PATH} replace />;

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    setError(null);
    if (!isConfigured()) return setError('Sign-in is not configured for this app.');
    setBusy(true);
    try {
      await auth.signIn(email.trim(), password);
    } catch {
      setError('Sign in failed. Check your email and password.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <Box maxW="md" mx="auto" p={6}>
      <Heading size="lg" mb={6}>Sign in</Heading>
      <form onSubmit={submit}>
        <Stack spacing={4}>
          <FormControl isRequired>
            <FormLabel>Email</FormLabel>
            <Input type="email" autoComplete="username" value={email} onChange={(e) => setEmail(e.target.value)} />
          </FormControl>
          <FormControl isRequired>
            <FormLabel>Password</FormLabel>
            <Input type="password" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} />
          </FormControl>
          {error && <Alert status="error"><AlertIcon />{error}</Alert>}
          <Button type="submit" colorScheme="brand" isLoading={busy}>Sign in</Button>
        </Stack>
      </form>
    </Box>
  );
}
