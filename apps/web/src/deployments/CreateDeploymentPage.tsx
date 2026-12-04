// REQ-022: a company creates a deployment with one persona. The limits are defaults the server sets.
import React, { useState } from 'react';
import { Alert, AlertIcon, Box, Button, Flex, FormControl, FormErrorMessage, FormLabel, Heading, Input, Stack, Text, Textarea } from '@chakra-ui/react';
import { useAuth } from '../auth/AuthProvider';
import { createDeployment, type Deployment, type FieldErrors } from './api';
import { DeploymentCreated } from './DeploymentCreated';

export function CreateDeploymentPage() {
  const auth = useAuth();
  const [name, setName] = useState('');
  const [prompt, setPrompt] = useState('');
  const [fields, setFields] = useState<FieldErrors>({});
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [created, setCreated] = useState<Deployment | null>(null);

  const cancel = () => { setName(''); setPrompt(''); setFields({}); setError(null); };

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    const missing: FieldErrors = {};
    if (!name.trim()) missing.persona_name = 'Persona name is required.';
    if (!prompt.trim()) missing.persona_system_prompt = 'Persona system prompt is required.';
    setFields(missing);
    setError(null);
    if (Object.keys(missing).length) return;
    setBusy(true);
    const result = await createDeployment({ persona_name: name.trim(), persona_system_prompt: prompt.trim() });
    setBusy(false);
    if (result.ok) return setCreated(result.deployment);
    setFields(result.fields);
    setError(result.message);
  };

  return (
    <Box maxW="2xl" mx="auto" p={6}>
      <Flex justify="flex-end" align="center" gap={3} mb={4}>
        {auth.status === 'signed-in' && <Text fontSize="sm">{auth.email}</Text>}
        <Button size="sm" variant="outline" onClick={() => void auth.signOut()}>Sign out</Button>
      </Flex>
      {created ? <DeploymentCreated deployment={created} /> : (
        <form onSubmit={submit} noValidate>
          <Stack spacing={4}>
            <Heading size="lg">Create deployment</Heading>
            <FormControl isRequired isInvalid={!!fields.persona_name}>
              <FormLabel>Persona name</FormLabel>
              <Input value={name} onChange={(e) => setName(e.target.value)} />
              <FormErrorMessage>{fields.persona_name}</FormErrorMessage>
            </FormControl>
            <FormControl isRequired isInvalid={!!fields.persona_system_prompt}>
              <FormLabel>Persona system prompt</FormLabel>
              <Textarea rows={5} value={prompt} onChange={(e) => setPrompt(e.target.value)} />
              <FormErrorMessage>{fields.persona_system_prompt}</FormErrorMessage>
            </FormControl>
            <Box>
              <Text>Max history turns: 10 (default)</Text>
              <Text>Rate limit per minute: 10 (default)</Text>
            </Box>
            {error && <Alert status="error"><AlertIcon />{error}</Alert>}
            <Flex justify="flex-end" gap={3}>
              <Button variant="ghost" onClick={cancel} isDisabled={busy}>Cancel</Button>
              <Button type="submit" colorScheme="brand" isLoading={busy}>Create</Button>
            </Flex>
          </Stack>
        </form>
      )}
    </Box>
  );
}
