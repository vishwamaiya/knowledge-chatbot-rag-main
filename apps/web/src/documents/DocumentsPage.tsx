// REQ-023 / REQ-024: upload documents to one deployment and replace them.
import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Link as RouterLink, useParams } from 'react-router-dom';
import { Alert, AlertIcon, Box, Button, Flex, FormControl, FormLabel, Heading, Input, Link, Stack, Table, Tbody, Td, Text, Th, Thead, Tr } from '@chakra-ui/react';
import { AccountBar } from '../auth/AccountBar';
import { DEPLOYMENTS_PATH } from '../deployments/paths';
import { listDocuments, sendDocument, type DocumentInfo } from './api';

type Outcome = { name: string; ok: boolean; text: string };

const warning = (names: string[]) =>
  `If a re-upload fails, ${names.join(', ')} stops being used for answers until a re-upload succeeds.`;

export function DocumentsPage() {
  const { deploymentId = '' } = useParams();
  const [documents, setDocuments] = useState<DocumentInfo[] | null>(null);
  const [failed, setFailed] = useState(false);
  const [files, setFiles] = useState<File[]>([]);
  const [confirming, setConfirming] = useState<string[]>([]);               // names the chosen files would replace
  const [target, setTarget] = useState<DocumentInfo | null>(null);          // document being replaced
  const [replacement, setReplacement] = useState<File | null>(null);
  const [outcomes, setOutcomes] = useState<Outcome[]>([]);
  const [busy, setBusy] = useState(false);
  const picker = useRef<HTMLInputElement>(null);

  const refresh = useCallback(async () => {
    const list = await listDocuments(deploymentId);
    setFailed(list === null);
    if (list) setDocuments(list);
  }, [deploymentId]);

  useEffect(() => { void refresh(); }, [refresh]);

  const send = async (queue: File[], documentId?: string) => {
    setBusy(true);
    setOutcomes([]);
    for (const file of queue) {                                             // one at a time, each with its own result
      const result = await sendDocument(deploymentId, file, documentId);
      const outcome = result.ok
        ? { name: file.name, ok: true, text: `Indexed (v${result.document.version})` }
        : { name: file.name, ok: false, text: result.message };
      setOutcomes((all) => [...all, outcome]);
    }
    await refresh();
    setBusy(false);
  };

  const reset = () => {
    setFiles([]);
    setConfirming([]);
    setTarget(null);
    setReplacement(null);
    if (picker.current) picker.current.value = '';
  };

  const upload = () => {
    const existing = new Set(documents?.map((d) => d.filename));
    const matching = files.map((f) => f.name).filter((name) => existing.has(name));
    if (matching.length) return setConfirming(matching);
    const queue = files;
    reset();
    void send(queue);
  };

  const confirmUpload = () => {
    const queue = files;
    reset();
    void send(queue);
  };

  const confirmReplace = () => {
    if (!target || !replacement) return;
    const [file, id] = [replacement, target.id];
    reset();
    void send([file], id);
  };

  return (
    <Box maxW="3xl" mx="auto" p={6}>
      <AccountBar />
      <Link as={RouterLink} to={DEPLOYMENTS_PATH}>Back to my deployments</Link>
      <Heading size="lg" my={3}>Documents</Heading>
      <Text mb={4}>Accepted: .txt and .md, up to 10 KB each, up to 100 documents per deployment.</Text>

      <Flex align="flex-end" gap={3} mb={4}>
        <FormControl>
          <FormLabel>Choose files</FormLabel>
          <Input ref={picker} type="file" multiple p={1} isDisabled={busy}
            onChange={(e) => { setFiles(Array.from(e.target.files ?? [])); setConfirming([]); setTarget(null); }} />
        </FormControl>
        <Button colorScheme="brand" onClick={upload} isLoading={busy} isDisabled={!files.length || documents === null}>Upload</Button>
      </Flex>

      {confirming.length > 0 && (
        <Stack borderWidth="1px" borderRadius="md" p={3} mb={4}>
          <Text>Re-upload {confirming.join(', ')}. {warning(confirming)}</Text>
          <Flex gap={3}>
            <Button size="sm" onClick={confirmUpload}>Continue</Button>
            <Button size="sm" variant="ghost" onClick={reset}>Cancel</Button>
          </Flex>
        </Stack>
      )}

      {target && (
        <Stack borderWidth="1px" borderRadius="md" p={3} mb={4}>
          <Heading size="sm">Re-upload {target.filename}</Heading>
          <Text>{warning([target.filename])}</Text>
          <FormControl>
            <FormLabel>New file</FormLabel>
            <Input type="file" p={1} onChange={(e) => setReplacement(e.target.files?.[0] ?? null)} />
          </FormControl>
          <Flex gap={3}>
            <Button size="sm" onClick={confirmReplace} isDisabled={!replacement}>Re-upload</Button>
            <Button size="sm" variant="ghost" onClick={reset}>Cancel</Button>
          </Flex>
        </Stack>
      )}

      <Stack mb={4}>
        {outcomes.map((o, i) => (
          <Alert key={i} status={o.ok ? 'success' : 'error'}><AlertIcon />{o.name}: {o.text}</Alert>
        ))}
      </Stack>

      {failed && <Alert status="error"><AlertIcon />Could not load the documents. Reload the page to try again.</Alert>}
      {!failed && documents === null && <Text>Loading…</Text>}
      {documents?.length === 0 && <Text>Knowledge base: empty</Text>}
      {!!documents?.length && (
        <Table size="sm">
          <Thead><Tr><Th>File</Th><Th>Version</Th><Th>Status</Th><Th /></Tr></Thead>
          <Tbody>
            {documents.map((d) => (
              <Tr key={d.id}>
                <Td>{d.filename}</Td>
                <Td>v{d.version}</Td>
                <Td>{d.indexed ? 'Indexed' : 'Not used in answers'}</Td>
                <Td textAlign="right">
                  <Button size="xs" isDisabled={busy} aria-label={`Replace ${d.filename}`}
                    onClick={() => { reset(); setTarget(d); }}>Replace</Button>
                </Td>
              </Tr>
            ))}
          </Tbody>
        </Table>
      )}
    </Box>
  );
}
