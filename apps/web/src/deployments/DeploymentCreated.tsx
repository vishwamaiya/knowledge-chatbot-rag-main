import React, { useState } from 'react';
import { Button, Code, Flex, Heading, Stack, Text } from '@chakra-ui/react';
import type { Deployment } from './api';

export function DeploymentCreated({ deployment }: { deployment: Deployment }) {
  const [copy, setCopy] = useState<'idle' | 'copied' | 'failed'>('idle');

  const copyKey = async () => {
    try {
      await navigator.clipboard.writeText(deployment.embed_key);
      setCopy('copied');
    } catch {                                                                // no clipboard access, e.g. not a secure context
      setCopy('failed');
    }
  };

  return (
    <Stack spacing={3}>
      <Heading size="lg">Deployment created</Heading>
      <Text>Persona: {deployment.persona_name}</Text>
      <Flex align="center" gap={3} wrap="wrap">
        <Text>Embed key: <Code wordBreak="break-all">{deployment.embed_key}</Code></Text>
        <Button size="sm" onClick={copyKey}>{copy === 'copied' ? 'Copied' : 'Copy'}</Button>
      </Flex>
      {copy === 'failed' && <Text role="alert">Could not copy. Select the key and copy it.</Text>}
      <Text>Knowledge base: empty (upload documents next)</Text>
    </Stack>
  );
}
