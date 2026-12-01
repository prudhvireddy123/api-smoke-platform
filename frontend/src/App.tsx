import { useMemo, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import {
  Alert,
  AppBar,
  Box,
  Button,
  Card,
  CardActionArea,
  CardContent,
  Chip,
  CircularProgress,
  Container,
  Divider,
  FormControl,
  Grid,
  InputLabel,
  MenuItem,
  Paper,
  Select,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableRow,
  Toolbar,
  Typography,
} from '@mui/material';
import MonitorHeartRoundedIcon from '@mui/icons-material/MonitorHeartRounded';
import ArrowBackRoundedIcon from '@mui/icons-material/ArrowBackRounded';
import { format, formatDistanceToNow } from 'date-fns';
import { fetchRun, fetchRuns, fetchSuites } from './api';
import type { SuiteSummary } from './types';
const environments = ['ALL', 'dev', 'test', 'stage', 'prod', 'demo'];
const color = (s: string): 'success' | 'error' | 'default' => (s === 'PASSED' ? 'success' : s === 'FAILED' ? 'error' : 'default');
const stamp = (v: string) => format(new Date(v), 'dd MMM yyyy, HH:mm:ss');
function Metric({ label, value, tone }: { label: string; value: string | number; tone?: string }) {
  return (
    <Card sx={{ height: '100%' }}>
      <CardContent>
        <Typography color="text.secondary" variant="body2">
          {label}
        </Typography>
        <Typography
          variant="h4"
          fontWeight={800}
          mt={1}
          color={tone === 'success' ? 'success.main' : tone === 'error' ? 'error.main' : 'text.primary'}
        >
          {value}
        </Typography>
      </CardContent>
    </Card>
  );
}
export default function App() {
  const [env, setEnv] = useState('ALL');
  const [selected, setSelected] = useState<SuiteSummary | null>(null);
  const [runId, setRunId] = useState<number | null>(null);
  const suitesQ = useQuery({ queryKey: ['suites', env], queryFn: () => fetchSuites(env), refetchInterval: 30000 });
  const suites = suitesQ.data ?? [];
  const runsQ = useQuery({
    queryKey: ['runs', selected?.suite_name, selected?.environment],
    queryFn: () => fetchRuns(selected!.suite_name, selected!.environment),
    enabled: !!selected,
  });
  const runs = runsQ.data ?? [];
  const activeId = runId ?? runs[0]?.id ?? null;
  const detailQ = useQuery({ queryKey: ['run', activeId], queryFn: () => fetchRun(activeId!), enabled: activeId !== null });
  const run = detailQ.data;
  const totals = useMemo(
    () => ({
      suites: new Set(suites.map((x) => x.suite_name)).size,
      passed: suites.filter((x) => x.status === 'PASSED').length,
      failed: suites.filter((x) => x.status === 'FAILED').length,
      tests: suites.reduce((n, x) => n + x.total_tests, 0),
    }),
    [suites],
  );
  return (
    <Box minHeight="100vh" bgcolor="background.default">
      <AppBar position="static" elevation={0} sx={{ bgcolor: '#17233b' }}>
        <Toolbar>
          <MonitorHeartRoundedIcon sx={{ mr: 1.5, color: '#8db0ff' }} />
          <Typography variant="h6" fontWeight={800} flexGrow={1}>
            API Smoke Monitor
          </Typography>
          <Chip label="READ ONLY" size="small" variant="outlined" sx={{ color: '#d8e3ff' }} />
        </Toolbar>
      </AppBar>
      <Container maxWidth="xl" sx={{ py: 4 }}>
        <Stack direction={{ xs: 'column', sm: 'row' }} justifyContent="space-between" alignItems={{ sm: 'center' }} spacing={2} mb={3}>
          <Box>
            <Typography variant="h5" fontWeight={800}>
              {selected ? selected.suite_name : 'Overview'}
            </Typography>
            <Typography color="text.secondary">
              {selected
                ? `Execution history and API test results · ${selected.environment.toUpperCase()}`
                : 'Suite health and latest execution status across environments'}
            </Typography>
          </Box>
          <Stack direction="row" spacing={1}>
            {selected ? (
              <Button
                startIcon={<ArrowBackRoundedIcon />}
                onClick={() => {
                  setSelected(null);
                  setRunId(null);
                }}
              >
                All suites
              </Button>
            ) : (
              <FormControl size="small" sx={{ minWidth: 140, bgcolor: 'white' }}>
                <InputLabel>Environment</InputLabel>
                <Select label="Environment" value={env} onChange={(e) => setEnv(e.target.value)}>
                  {environments.map((x) => (
                    <MenuItem key={x} value={x}>
                      {x.toUpperCase()}
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>
            )}
          </Stack>
        </Stack>
        {suitesQ.isLoading ? (
          <Box textAlign="center" py={8}>
            <CircularProgress />
          </Box>
        ) : suitesQ.isError ? (
          <Alert severity="error">
            Cannot load suites. Check that the FastAPI service is running at {import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000'}.
          </Alert>
        ) : !selected ? (
          <>
            <Grid container spacing={2} mb={3}>
              <Grid item xs={6} md={3}>
                <Metric label="Suites" value={totals.suites} />
              </Grid>
              <Grid item xs={6} md={3}>
                <Metric label="Latest passed" value={totals.passed} tone="success" />
              </Grid>
              <Grid item xs={6} md={3}>
                <Metric label="Latest failed" value={totals.failed} tone="error" />
              </Grid>
              <Grid item xs={6} md={3}>
                <Metric label="API checks (latest)" value={totals.tests} />
              </Grid>
            </Grid>
            <Typography variant="h6" fontWeight={700} mb={2}>
              Suites
            </Typography>
            {suites.length === 0 ? (
              <Paper sx={{ p: 5, textAlign: 'center' }}>No suite executions found. Run a suite using the Python CLI first.</Paper>
            ) : (
              <Grid container spacing={2}>
                {suites.map((s) => (
                  <Grid item xs={12} sm={6} lg={4} key={`${s.suite_name}-${s.environment}`}>
                    <Card sx={{ height: '100%' }}>
                      <CardActionArea
                        sx={{ height: '100%' }}
                        onClick={() => {
                          setSelected(s);
                          setRunId(null);
                        }}
                      >
                        <CardContent>
                          <Stack direction="row" justifyContent="space-between" alignItems="center">
                            <Typography variant="h6" fontWeight={700}>
                              {s.suite_name}
                            </Typography>
                            <Chip size="small" color={color(s.status)} label={s.status} />
                          </Stack>
                          <Stack direction="row" spacing={1} my={2}>
                            <Chip size="small" variant="outlined" label={s.environment.toUpperCase()} />
                            <Typography variant="body2" color="text.secondary">
                              {s.total_tests} API tests
                            </Typography>
                          </Stack>
                          <Stack direction="row" spacing={2}>
                            <Typography color="success.main" variant="body2">
                              ✓ {s.passed_tests} passed
                            </Typography>
                            <Typography color="error.main" variant="body2">
                              ✕ {s.failed_tests} failed
                            </Typography>
                          </Stack>
                          <Divider sx={{ my: 2 }} />
                          <Typography variant="caption" color="text.secondary">
                            Last run {formatDistanceToNow(new Date(s.started_at), { addSuffix: true })} · {s.duration_ms.toFixed(0)} ms
                          </Typography>
                        </CardContent>
                      </CardActionArea>
                    </Card>
                  </Grid>
                ))}
              </Grid>
            )}
          </>
        ) : (
          <>
            <Grid container spacing={2} mb={3}>
              <Grid item xs={6} md={3}>
                <Metric label="Total tests" value={run?.total_tests ?? selected.total_tests} />
              </Grid>
              <Grid item xs={6} md={3}>
                <Metric label="Passed" value={run?.passed_tests ?? selected.passed_tests} tone="success" />
              </Grid>
              <Grid item xs={6} md={3}>
                <Metric label="Failed" value={run?.failed_tests ?? selected.failed_tests} tone="error" />
              </Grid>
              <Grid item xs={6} md={3}>
                <Metric label="Duration" value={`${(run?.duration_ms ?? selected.duration_ms).toFixed(0)} ms`} />
              </Grid>
            </Grid>
            <Grid container spacing={3}>
              <Grid item xs={12} md={3}>
                <Paper sx={{ p: 2 }}>
                  <Typography fontWeight={700} mb={1}>
                    Execution history
                  </Typography>
                  {runsQ.isLoading ? (
                    <CircularProgress size={22} />
                  ) : runs.length === 0 ? (
                    'No runs'
                  ) : (
                    <Stack spacing={1}>
                      {runs.map((r) => (
                        <Button
                          key={r.id}
                          variant={activeId === r.id ? 'contained' : 'outlined'}
                          color={color(r.status)}
                          onClick={() => setRunId(r.id)}
                          sx={{ justifyContent: 'space-between', textTransform: 'none' }}
                        >
                          <Box textAlign="left">
                            <Typography variant="body2">Run #{r.id}</Typography>
                            <Typography variant="caption">{format(new Date(r.started_at), 'dd MMM, HH:mm')}</Typography>
                          </Box>
                          <Chip size="small" label={r.status} />
                        </Button>
                      ))}
                    </Stack>
                  )}
                </Paper>
              </Grid>
              <Grid item xs={12} md={9}>
                <Paper sx={{ p: 2 }}>
                  <Stack direction="row" justifyContent="space-between" alignItems="center" mb={2}>
                    <Box>
                      <Typography variant="h6" fontWeight={700}>
                        API test results
                      </Typography>
                      <Typography variant="caption" color="text.secondary">
                        {run ? `Run #${run.id} · ${stamp(run.started_at)}` : 'Loading selected run...'}
                      </Typography>
                    </Box>
                    {run && <Chip color={color(run.status)} label={run.status} />}
                  </Stack>
                  {detailQ.isLoading ? (
                    <CircularProgress />
                  ) : detailQ.isError ? (
                    <Alert severity="error">Unable to load run details.</Alert>
                  ) : (
                    run && (
                      <Table size="small">
                        <TableHead>
                          <TableRow>
                            <TableCell>Test</TableCell>
                            <TableCell>Method / Endpoint</TableCell>
                            <TableCell>HTTP</TableCell>
                            <TableCell>Latency</TableCell>
                            <TableCell>Status</TableCell>
                          </TableRow>
                        </TableHead>
                        <TableBody>
                          {run.results.map((r) => (
                            <TableRow hover key={r.id}>
                              <TableCell fontWeight={600}>{r.test_name}</TableCell>
                              <TableCell>
                                <Chip size="small" variant="outlined" label={r.method} sx={{ mr: 1 }} />
                                {r.endpoint}
                              </TableCell>
                              <TableCell>{r.http_status_code ?? '—'}</TableCell>
                              <TableCell>{r.response_time_ms?.toFixed(1) ?? '—'} ms</TableCell>
                              <TableCell>
                                <Chip size="small" color={color(r.status)} label={r.status} />
                              </TableCell>
                            </TableRow>
                          ))}
                        </TableBody>
                      </Table>
                    )
                  )}
                </Paper>
                {run && (
                  <Paper sx={{ p: 2, mt: 2 }}>
                    <Typography variant="h6" fontWeight={700} mb={2}>
                      Assertion details
                    </Typography>
                    {run.results.map((r) => (
                      <Box key={r.id} mb={2}>
                        <Typography fontWeight={700} mb={1}>
                          {r.test_name}
                        </Typography>
                        {r.assertion_results.length === 0 && (
                          <Typography variant="body2" color="text.secondary">
                            {r.error_message ?? 'No assertions configured'}
                          </Typography>
                        )}
                        {r.assertion_results.map((a, i) => (
                          <Stack key={i} direction={{ xs: 'column', sm: 'row' }} spacing={1} alignItems={{ sm: 'center' }} py={0.5}>
                            <Chip size="small" color={a.passed ? 'success' : 'error'} label={a.passed ? 'PASS' : 'FAIL'} />
                            <Typography variant="body2">
                              {a.type}
                              {a.path ? ` · ${a.path}` : ''}
                            </Typography>
                            <Typography variant="caption" color="text.secondary">
                              Expected: {JSON.stringify(a.expected)} · Actual: {JSON.stringify(a.actual)}
                            </Typography>
                          </Stack>
                        ))}
                        {r.error_message && (
                          <Alert severity="error" sx={{ mt: 1 }}>
                            {r.error_message}
                          </Alert>
                        )}
                        <Divider sx={{ mt: 1 }} />
                      </Box>
                    ))}
                  </Paper>
                )}
              </Grid>
            </Grid>
          </>
        )}
        <Typography variant="caption" color="text.secondary" display="block" textAlign="center" mt={4}>
          Read-only dashboard · Python CLI writes results · Auto-refresh every 30 seconds
        </Typography>
      </Container>
    </Box>
  );
}
