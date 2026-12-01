export type SuiteSummary = {
  suite_name: string;
  environment: string;
  status: string;
  total_tests: number;
  passed_tests: number;
  failed_tests: number;
  started_at: string;
  duration_ms: number;
};
export type Assertion = {
  type: string;
  path?: string;
  name?: string;
  operator?: string;
  expected: unknown;
  actual: unknown;
  passed: boolean;
  error?: string | null;
};
export type TestResult = {
  id: number;
  test_name: string;
  method: string;
  endpoint: string;
  status: string;
  http_status_code: number | null;
  response_time_ms: number | null;
  request_details: Record<string, unknown>;
  response_body: unknown;
  assertion_results: Assertion[];
  error_message: string | null;
  started_at: string;
  completed_at: string;
};
export type SuiteRun = {
  id: number;
  suite_name: string;
  environment: string;
  config_version: string;
  status: string;
  total_tests: number;
  passed_tests: number;
  failed_tests: number;
  started_at: string;
  completed_at: string;
  duration_ms: number;
  results: TestResult[];
};
