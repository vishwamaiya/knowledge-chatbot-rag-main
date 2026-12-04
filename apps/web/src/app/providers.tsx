// Scaffold-owned glue file (STORY-105). Modules register at the markers below; do not edit the marked lines by hand.
// knm:imports
import { AuthProvider } from '../auth/AuthProvider';
import { ChakraAppProvider } from '../styling/ChakraAppProvider'; // knm:module chakra-styling

export const providers = [
  // knm:entries
  { id: 'chakra-styling', component: ChakraAppProvider }, // knm:module chakra-styling
  { id: 'auth', component: AuthProvider },
  // knm:entries-end
];
