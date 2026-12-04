// Jest for a React app: jsdom, TypeScript through ts-jest, Testing Library matchers and polyfills from src/testing/setup.ts,
// coverage gate on application code (scaffold glue excluded).
module.exports = {
  testEnvironment: 'jsdom',
  roots: ['<rootDir>/src', '<rootDir>/tests'],
  testMatch: ['**/*.test.ts', '**/*.test.tsx'],
  transform: { '^.+\\.tsx?$': 'ts-jest' },
  setupFilesAfterEnv: ['<rootDir>/src/testing/setup.ts'],
  // The entry point test compiles the whole app inside one test: more than the default 5 s on a cold cache.
  testTimeout: 30000,
  // Jest cannot parse import.meta.env: the one module that reads it is replaced by a stub.
  moduleNameMapper: { '^\\.{1,2}/(.*/)?firebaseConfig$': '<rootDir>/src/testing/firebaseConfig.stub.ts' },
  collectCoverageFrom: ['src/**/*.{ts,tsx}', '!src/app/{providers,router,theme,config}.{ts,tsx}', '!src/main.tsx', '!src/auth/firebaseConfig.ts', '!**/*.d.ts'],
  coverageThreshold: { global: { statements: 80, lines: 80, functions: 80, branches: 70 } }
};
