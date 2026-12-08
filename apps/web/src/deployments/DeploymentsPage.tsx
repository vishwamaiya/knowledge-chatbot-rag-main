// The company's deployments; documents are uploaded from here.
import React, { useEffect, useState } from 'react';
import { Link as RouterLink } from 'react-router-dom';
import { Alert, AlertIcon, Box, Button, Flex, Heading, Link, Stack, Text } from '@chakra-ui/react';
import { AccountBar } from '../auth/AccountBar';
import { listDeployments, type DeploymentSummary } from './api';
import { documentsPath, NEW_DEPLOYMENT_PATH } from './paths';

export function DeploymentsPage() {
  const [deployments, setDeployments] = useState<DeploymentSummary[] | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let current = true;
    void listDeployments().then((list) => {
      if (!current) return;
      setDeployments(list);
      setFailed(list === null);
    });
    return () => { current = false; };
  }, []);

  return (
    <Box maxW="2xl" mx="auto" p={6}>
      <AccountBar />
      <Flex justify="space-between" align="center" mb={4} gap={3}>
        <Heading size="lg">My deployments</Heading>
        <Button as={RouterLink} to={NEW_DEPLOYMENT_PATH} colorScheme="brand">Create deployment</Button>
      </Flex>
      {failed && <Alert status="error"><AlertIcon />Could not load your deployments. Reload the page to try again.</Alert>}
      {!failed && deployments === null && <Text>Loading…</Text>}
      {deployments?.length === 0 && <Text>You have no deployments yet.</Text>}
      <Stack spacing={2}>
        {deployments?.map((d) => (
          <Flex key={d.id} justify="space-between" borderWidth="1px" borderRadius="md" p={3} gap={3}>
            <Text>{d.persona_name}</Text>
            <Link as={RouterLink} to={documentsPath(d.id)} aria-label={`Documents of ${d.persona_name}`}>Documents</Link>
          </Flex>
        ))}
      </Stack>
    </Box>
  );
}
