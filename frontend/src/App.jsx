import { useState, useRef } from "react";
import { Routes, Route, Link } from "react-router-dom";
import "@radix-ui/themes/styles.css"; 
import { 
  Flex, Text, Button, Heading, TextArea, Box, Card, 
  Badge, Container, Separator, Theme, Grid, Link as RadixLink 
} from "@radix-ui/themes";

// pipeline:
// 1. User uploads CV (file or text)
// 2. Frontend sends CV to backend
// 3. Backend processes CV, generates semantic embedding, and queries Adzuna API
// 4. Backend returns matched jobs with relevance scores and explanations
// 5. Frontend displays results with visual indicators of match strength and reasoning




// --- COMPONENTS ---

const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

const Navbar = () => (
  <Box py="4" px="6" style={{ borderBottom: '1px solid var(--gray-5)', backgroundColor: 'var(--gray-2)' }}>
    <Container size="4">
      <Flex justify="between" align="center">
        <Heading size="5" color="iris">AI Job Matching App</Heading>
        <Flex gap="5">
          <Link to="/" style={{ textDecoration: 'none' }}>
            <Text size="2" weight="bold" color="gray" highContrast style={{ cursor: 'pointer' }}>Analyse your CV</Text>
          </Link>
          <Link to="/about" style={{ textDecoration: 'none' }}>
            <Text size="2" weight="bold" color="gray" highContrast style={{ cursor: 'pointer' }}>About This App</Text>
          </Link>
        </Flex>
      </Flex>
    </Container>
  </Box>
);

const AboutPage = () => (
  <Container size="2" p="4">
    <Flex direction="column" gap="5" mt="6">
      <Card size="3">
        <Heading size="7" mb="2">About This App</Heading>
        <Text color="gray" size="2" mb="4">Developed by <b>Sam Tran</b></Text>
        
        <Separator size="4" mb="4" />

        <Box mb="4">
          <Heading size="4" mb="2" color="iris">What it does</Heading>
          <Text size="3" style={{ lineHeight: '1.6' }}>
            This application uses semantic NLP (Natural Language Processing) to compare your CV 
            against Adzuna's live job listings. Unlike traditional keyword searches, it understands the 
            context of your experience to find the best career fit.
          </Text>
        </Box>

        <Box mb="4">
          <Heading size="4" mb="2" color="iris">How to use it</Heading>
          <Text size="3" style={{ lineHeight: '1.6' }}>
            Use synthetic or redacted CVs for demonstrations; inferred search terms are sent to Adzuna.<br/><br/>
            1. <b>Upload:</b> Choose your CV file (PDF/Docx) or paste the text directly.<br/>
            2. <b>Match:</b> Click "Match Jobs" to analyse your CV.<br/>
            3. <b>Review:</b> Browse the results on the right to see your job matches and explore the opportunities further by clicking on each job listing link.
          </Text>
        </Box>

        <Box>
          <Heading size="4" mb="2" color="iris">Match Score Meaning</Heading>
          <Text size="3" style={{ lineHeight: '1.6' }}>
            This heuristic score estimates semantic alignment with the retrieved listings. It is not a hiring probability or an assessment of CV quality.
          </Text>
          <Flex direction="column" gap="2" mt="2">
            <Text size="2">• <Badge color="green">Strong</Badge>: Higher semantic alignment among the retrieved roles.</Text>
            <Text size="2">• <Badge color="orange">Average</Badge>: Moderate alignment among the retrieved roles.</Text>
            <Text size="2">• <Badge color="red">Low</Badge>: Lower alignment among the retrieved roles.</Text>
          </Flex>
        </Box>
      </Card>
    </Flex>
  </Container>
);

// --- MAIN CONTENT COMPONENT ---

const MatcherPage = ({ 
  cvText, setCvText, handleMatch, handleFileUpload, fileInputRef, 
  loading, previewUrl, fileType, setPreviewUrl, results, activeQuery, rating, debugMsg 
}) => (
  <Container size="4" p="4">
    <Heading size="8" align="center" mt="4" mb="6">AI Job Matching App</Heading>
    
    <Grid columns={{ initial: "1", md: "2" }} gap="6" align="start">
      {/* left Column */}
      <Flex direction="column" gap="4">
        <Card size="3" variant="surface">
          <Flex direction="column" gap="3">
            <Text as="label" size="2" weight="bold" color="gray">Upload Resume (PDF/Docx)</Text>
            <input type="file" ref={fileInputRef} onChange={handleFileUpload} style={{ display: 'none' }} />
            <Button variant="soft" onClick={() => fileInputRef.current.click()} disabled={loading}>Choose File</Button>
            <Separator size="4" my="2" />
            <Text as="label" size="2" weight="bold" color="gray">Or Paste CV Text</Text>
            <TextArea placeholder="Paste CV content here..." value={cvText} onChange={(e) => setCvText(e.target.value)} rows={6} variant="classic" />
            <Button onClick={handleMatch} disabled={!cvText || loading} loading={loading} size="3" variant="solid">Match Jobs</Button>
          </Flex>
        </Card>

        {previewUrl && fileType === "application/pdf" && (
          <Card size="2">
            <Flex direction="column" gap="2">
              <Flex justify="between" align="center">
                <Text size="2" weight="bold">Document Preview</Text>
                <Button variant="ghost" color="red" size="1" onClick={() => setPreviewUrl(null)}>Close Preview</Button>
              </Flex>
              <iframe src={previewUrl} width="100%" height="600px" style={{ borderRadius: 'var(--radius-2)', border: 'none' }} />
            </Flex>
          </Card>
        )}
      </Flex>

      {/* right Column */}
      <Flex direction="column" gap="4">
        {results.length > 0 ? (
          <>
            <Card variant="classic" style={{ borderLeft: `4px solid var(--${rating?.color || 'gray'}-9)` }}>
              <Flex justify="between" align="center">
                <Box>
                  <Text size="1" color="gray" weight="bold" uppercase>Extracted Search Query</Text>
                  <Heading size="4" color="iris">"{activeQuery}"</Heading>
                </Box>
                <Flex direction="column" align="end" gap="1">
                  <Text size="1" color="gray" weight="bold">RELATIVE MATCH</Text>
                  <Badge size="2" variant="soft" color={rating?.color}>
                    {rating?.label}
                  </Badge>
                </Flex>
              </Flex>
            </Card>

            {/* demonstration log */}
            {debugMsg && (
              <Card variant="surface" size="1" style={{ backgroundColor: 'var(--gray-3)', border: '1px dashed var(--iris-7)' }}>
                <Text size="1" color="iris" style={{ fontFamily: 'monospace' }}>
                  <b>System Log:</b> {debugMsg}
                </Text>
              </Card>
            )}

            {results.map((job, i) => (
              <Card key={i} size="2">
                <Flex direction="column" gap="3">
                  <Flex justify="between" align="start">                    
                    <Box style={{ flex: 1 }}>                      
                      <Heading size="4" mb="1">{job.title}</Heading>
                      <Text color="gray" size="2" weight="medium">{job.company} • {job.location}</Text>
                    </Box>
                    <Flex direction="column" align="end" gap="1">
                      <Badge color="green" variant="surface" size="2">{Math.round(job.score * 100)}% Match</Badge>
                      {job.match_reasons && (
                        <Badge size="1" color={job.match_reasons.seniority_fit === "Match" ? "blue" : "amber"}>
                          {job.match_reasons.seniority_fit} Seniority
                        </Badge>
                      )}
                    </Flex>
                  </Flex>

                  <Box>
                    <Text weight="bold" size="2">Semantic Evidence:</Text>
                    <ul style={{ margin: '8px 0', paddingLeft: '1.25rem', color: 'var(--gray-11)' }}>
                      {job.top_chunks.map((chunk, idx) => (
                        <li key={idx} style={{ marginBottom: '4px' }}>
                          <Text size="2" italic>"{chunk}"</Text>
                        </li>
                      ))}
                    </ul>
                    {job.match_reasons && (
                      <Text size="1" color="gray">Skill Alignment: {job.match_reasons.skill_alignment}%</Text>
                    )}
                  </Box>

                  <Separator size="4" />
                  
                  <Text size="2" color="gray" style={{ lineHeight: '1.5' }}>{job.description?.slice(0, 150)}...</Text>
                  
                  <Flex justify="end">
                    <RadixLink href={job.url} target="_blank" weight="bold" size="2">View Full Job Posting →</RadixLink>
                  </Flex>
                </Flex>
              </Card>
            ))}
          </>
        ) : (
          <Card size="3" variant="soft" style={{ borderStyle: 'dashed', textAlign: 'center' }}>
            <Text color="gray">{debugMsg || "No results yet. Upload or paste a CV to see job matches."}</Text>
          </Card>
        )}
      </Flex>
    </Grid>
  </Container>
);

// --- MAIN APP ---

function App() {
  const [cvText, setCvText] = useState("");
  const [results, setResults] = useState([]);
  const [activeQuery, setActiveQuery] = useState(""); 
  const [debugMsg, setDebugMsg] = useState(""); // demonstration purpose
  const [loading, setLoading] = useState(false);
  const fileInputRef = useRef(null);
  const [previewUrl, setPreviewUrl] = useState(null);
  const [fileType, setFileType] = useState("");

  const handleFileUpload = async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    setPreviewUrl(URL.createObjectURL(file));
    setFileType(file.type);
    const formData = new FormData();
    formData.append("file", file);
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/match-file`, { method: "POST", body: formData });
      const data = await res.json();
      if (!res.ok) {
        setResults([]);
        setDebugMsg(data.detail || 'Matching request failed.');
        return;
      }
      setResults(data.results || []);
      setActiveQuery(data.query_used || ""); 
      setDebugMsg(data.debug || "");
    } catch (err) { 
      console.error(err); 
      setDebugMsg("Error connecting to backend.");
    } finally { setLoading(false); }
  };

  const handleMatch = async () => {
    if (!cvText) return;
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/match-real`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ cv: cvText }),
      });
      const data = await res.json();
      if (!res.ok) {
        setResults([]);
        setDebugMsg(data.detail || 'Matching request failed.');
        return;
      }
      setResults(data.results || []);
      setActiveQuery(data.query_used || "");
      setDebugMsg(data.debug || "");
    } catch (err) { 
      console.error(err); 
      setDebugMsg("Error connecting to backend.");
    } finally { setLoading(false); }
  };

  const getCvRating = () => {
    if (results.length === 0) return null;
    const topScore = results[0].score;
    // scoring colour grading system
    if (topScore > 0.60) return { label: "Strong Match", color: "green" };
    if (topScore > 0.40) return { label: "Average Match", color: "orange" };
    return { label: "Low Match - Optimize Keywords", color: "red" };
  };

  return (
    <Theme appearance="dark" accentColor="iris" panelBackground="solid" radius="large">
      <Box style={{ backgroundColor: 'var(--gray-1)', minHeight: '100vh' }}>
        <Navbar />
        <Routes>
          <Route path="/" element={
            <MatcherPage 
              cvText={cvText} setCvText={setCvText} handleMatch={handleMatch} 
              handleFileUpload={handleFileUpload} fileInputRef={fileInputRef}
              loading={loading} previewUrl={previewUrl} fileType={fileType}
              setPreviewUrl={setPreviewUrl} results={results} 
              activeQuery={activeQuery} rating={getCvRating()}
              debugMsg={debugMsg}
            />
          } />
          <Route path="/about" element={<AboutPage />} />
        </Routes>
      </Box>
    </Theme>
  );
}

export default App;
