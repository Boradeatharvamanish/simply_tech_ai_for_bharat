# Design Document: Post-Production Video Analysis

## Overview

The Post-Production Video Analysis feature provides comprehensive AI-powered analysis of pre-upload videos for content creators. This system analyzes videos before they are published to social media platforms, offering actionable insights to optimize content performance. The feature integrates multiple AWS AI services (Rekognition for visual analysis, Transcribe for speech analysis, Comprehend for sentiment analysis) and uses Amazon Bedrock Nova 2 Lite to generate comprehensive feedback reports with performance predictions and actionable suggestions.

The system replaces the existing simple post-publication video analytics with a sophisticated pre-upload analysis pipeline that helps creators optimize their content before publishing, maximizing engagement potential and reducing the need for post-publication corrections.

## Architecture

```mermaid
graph TB
    subgraph "Frontend Layer"
        UI[React Video Upload UI]
        Dashboard[AI Suggestions Dashboard]
    end
    
    subgraph "API Gateway Layer"
        APIGW[API Gateway REST API]
    end
    
    subgraph "Storage Layer"
        S3[S3 Video Storage Bucket]
    end
    
    subgraph "Lambda Processing Layer"
        UploadLambda[Upload URL Generator Lambda]
        AnalysisLambda[Video Analysis Orchestrator Lambda]
        ResultsLambda[Results Retrieval Lambda]
    end
    
    subgraph "AWS AI Services"
        Rekognition[Amazon Rekognition<br/>Visual Analysis]
        Transcribe[Amazon Transcribe<br/>Speech-to-Text]
        Comprehend[Amazon Comprehend<br/>Sentiment Analysis]
        Bedrock[Amazon Bedrock Nova 2 Lite<br/>AI Feedback Generation]
    end
    
    subgraph "Data Layer"
        DynamoDB[(DynamoDB<br/>Analysis Results Table)]
    end
    
    UI -->|1. Request Upload URL| APIGW
    APIGW --> UploadLambda
    UploadLambda -->|2. Generate Presigned URL| S3
    UploadLambda -->|3. Return URL| UI
    UI -->|4. Upload Video| S3
    UI -->|5. Trigger Analysis| APIGW
    APIGW --> AnalysisLambda
    AnalysisLambda -->|6a. Detect Faces & Emotions| Rekognition
    AnalysisLambda -->|6b. Detect Objects & Scenes| Rekognition
    AnalysisLambda -->|6c. Detect Scene Transitions| Rekognition
    AnalysisLambda -->|7. Transcribe Audio| Transcribe
    AnalysisLambda -->|8. Analyze Sentiment| Comprehend
    AnalysisLambda -->|9. Generate AI Feedback| Bedrock
    AnalysisLambda -->|10. Store Results| DynamoDB
    UI -->|11. Poll for Results| APIGW
    APIGW --> ResultsLambda
    ResultsLambda -->|12. Retrieve Results| DynamoDB
    ResultsLambda -->|13. Return Analysis| Dashboard
```

## Main Processing Workflow

```mermaid
sequenceDiagram
    participant Creator as Content Creator
    participant UI as React UI
    participant API as API Gateway
    participant Upload as Upload Lambda
    participant S3 as S3 Bucket
    participant Analysis as Analysis Lambda
    participant Rek as Rekognition
    participant Trans as Transcribe
    participant Comp as Comprehend
    participant Nova as Bedrock Nova 2
    participant DB as DynamoDB
    
    Creator->>UI: Select video file
    UI->>API: POST /video-analysis/upload-url
    API->>Upload: Invoke
    Upload->>S3: Generate presigned URL
    Upload-->>UI: Return presigned URL + analysis_id
    UI->>S3: PUT video to presigned URL
    S3-->>UI: Upload complete
    UI->>API: POST /video-analysis/analyze
    API->>Analysis: Invoke with S3 key
    Analysis->>DB: Create analysis record (status: processing)
    
    par Parallel AI Analysis
        Analysis->>Rek: DetectFaces
        Rek-->>Analysis: Face & emotion data
        Analysis->>Rek: DetectLabels
        Rek-->>Analysis: Objects & scenes
        Analysis->>Rek: GetSegmentDetection
        Rek-->>Analysis: Scene transitions
    and
        Analysis->>Trans: StartTranscriptionJob
        Trans-->>Analysis: Transcription text
    end
    
    Analysis->>Comp: DetectSentiment on transcript
    Comp-->>Analysis: Sentiment scores
    Analysis->>Comp: DetectKeyPhrases
    Comp-->>Analysis: Key phrases
    Analysis->>Nova: Generate comprehensive feedback
    Nova-->>Analysis: AI insights & suggestions
    Analysis->>DB: Update analysis record (status: complete)
    
    loop Poll for results
        UI->>API: GET /video-analysis/results/{analysis_id}
        API->>DB: Query analysis record
        DB-->>UI: Return analysis results
    end
    
    UI->>Creator: Display AI Suggestions Dashboard
```

## Components and Interfaces

### Component 1: Upload URL Generator Lambda

**Purpose**: Generate secure presigned URLs for direct video upload to S3 and create analysis tracking records

**Interface**:
```pascal
FUNCTION generateUploadUrl(request)
  INPUT: request {creator_id, filename, content_type}
  OUTPUT: response {upload_url, analysis_id, expires_in}
END FUNCTION
```

**Responsibilities**:
- Validate file format (MP4, MOV, AVI only)
- Generate unique analysis ID
- Create presigned S3 URL with 15-minute expiration
- Initialize analysis record in DynamoDB with status "pending_upload"
- Return upload URL and analysis ID to client

### Component 2: Video Analysis Orchestrator Lambda

**Purpose**: Coordinate all AI service calls and aggregate results into comprehensive analysis

**Interface**:
```pascal
FUNCTION orchestrateVideoAnalysis(request)
  INPUT: request {analysis_id, s3_key, creator_id}
  OUTPUT: response {status, message}
END FUNCTION
```

**Responsibilities**:
- Update analysis status to "processing"
- Invoke Rekognition for visual analysis (faces, objects, scenes, transitions)
- Invoke Transcribe for speech-to-text conversion
- Invoke Comprehend for sentiment and entity analysis
- Aggregate all analysis data
- Invoke Bedrock Nova 2 Lite for AI feedback generation
- Calculate performance predictions
- Store complete analysis results in DynamoDB
- Update analysis status to "complete" or "failed"

### Component 3: Results Retrieval Lambda

**Purpose**: Retrieve analysis results and serve them to the frontend

**Interface**:
```pascal
FUNCTION getAnalysisResults(request)
  INPUT: request {analysis_id, creator_id}
  OUTPUT: response {status, analysis_data}
END FUNCTION
```

**Responsibilities**:
- Validate creator ownership of analysis
- Retrieve analysis record from DynamoDB
- Return analysis results with appropriate status
- Handle polling requests efficiently

### Component 4: React Video Upload UI

**Purpose**: Provide intuitive interface for video upload and analysis initiation

**Interface**:
```pascal
COMPONENT VideoUploadUI
  PROPERTIES: {user, onAnalysisComplete}
  STATE: {selectedFile, uploadProgress, analysisId, isAnalyzing}
  
  METHODS:
    handleFileSelect(file)
    uploadVideo()
    triggerAnalysis()
    pollForResults()
END COMPONENT
```

**Responsibilities**:
- File selection with drag-and-drop support
- Format validation (MP4, MOV, AVI)
- Upload progress indicator
- Analysis status tracking
- Error handling and user feedback

### Component 5: AI Suggestions Dashboard

**Purpose**: Display comprehensive analysis results with visualizations and actionable insights

**Interface**:
```pascal
COMPONENT AISuggestionsDashboard
  PROPERTIES: {analysisData, user}
  STATE: {selectedTab, expandedSections}
  
  METHODS:
    renderVisualAnalysis()
    renderSpeechAnalysis()
    renderSentimentAnalysis()
    renderPerformancePredictions()
    renderActionableSuggestions()
END COMPONENT
```

**Responsibilities**:
- Display visual analysis results (faces, emotions, objects, scenes)
- Show speech analysis (transcription, clarity, speed, filler words)
- Present sentiment analysis with charts
- Display performance predictions with confidence scores
- Provide prioritized actionable suggestions
- Export analysis report

## Data Models

### Model 1: VideoAnalysis

```pascal
STRUCTURE VideoAnalysis
  analysis_id: String (UUID, Primary Key)
  creator_id: String (Sort Key)
  s3_key: String
  filename: String
  file_size: Number
  content_type: String
  status: String (pending_upload | processing | complete | failed)
  created_at: Timestamp
  updated_at: Timestamp
  
  // Visual Analysis Results
  visual_analysis: VisualAnalysisData
  
  // Speech Analysis Results
  speech_analysis: SpeechAnalysisData
  
  // Sentiment Analysis Results
  sentiment_analysis: SentimentAnalysisData
  
  // AI Feedback
  ai_feedback: AIFeedbackData
  
  // Performance Predictions
  predictions: PerformancePredictions
  
  // Error information (if failed)
  error_message: String (optional)
  error_details: Object (optional)
END STRUCTURE
```

**Validation Rules**:
- analysis_id must be valid UUID v4
- creator_id must exist in creators table
- status must be one of: pending_upload, processing, complete, failed
- file_size must be between 1MB and 500MB
- content_type must be video/mp4, video/quicktime, or video/x-msvideo

### Model 2: VisualAnalysisData

```pascal
STRUCTURE VisualAnalysisData
  faces_detected: Array<FaceData>
  emotions_summary: EmotionsSummary
  objects_detected: Array<ObjectData>
  scenes_detected: Array<SceneData>
  scene_transitions: Array<TransitionData>
  visual_quality_score: Number (0-100)
  dominant_colors: Array<ColorData>
END STRUCTURE

STRUCTURE FaceData
  timestamp: Number (seconds)
  confidence: Number (0-100)
  emotions: Object {happy, sad, angry, surprised, etc.}
  age_range: Object {low, high}
  gender: String
END STRUCTURE

STRUCTURE EmotionsSummary
  dominant_emotion: String
  emotion_distribution: Object {emotion: percentage}
  emotional_consistency_score: Number (0-100)
END STRUCTURE

STRUCTURE ObjectData
  name: String
  confidence: Number (0-100)
  timestamp: Number (seconds)
  bounding_box: Object {left, top, width, height}
END STRUCTURE

STRUCTURE SceneData
  scene_type: String (indoor, outdoor, studio, etc.)
  timestamp_start: Number (seconds)
  timestamp_end: Number (seconds)
  confidence: Number (0-100)
END STRUCTURE

STRUCTURE TransitionData
  timestamp: Number (seconds)
  transition_type: String (cut, fade, dissolve)
  confidence: Number (0-100)
END STRUCTURE
```

**Validation Rules**:
- All confidence scores must be between 0 and 100
- Timestamps must be non-negative and within video duration
- Emotion distribution percentages must sum to 100

### Model 3: SpeechAnalysisData

```pascal
STRUCTURE SpeechAnalysisData
  transcript: String
  word_count: Number
  speaking_duration: Number (seconds)
  speaking_speed: Number (words per minute)
  clarity_score: Number (0-100)
  filler_words: FillerWordsAnalysis
  pause_patterns: PauseAnalysis
  speech_segments: Array<SpeechSegment>
END STRUCTURE

STRUCTURE FillerWordsAnalysis
  total_count: Number
  filler_words_list: Array<FillerWord>
  filler_word_rate: Number (per minute)
  impact_score: Number (0-100, higher = more impact on clarity)
END STRUCTURE

STRUCTURE FillerWord
  word: String (um, uh, like, you know, etc.)
  count: Number
  timestamps: Array<Number>
END STRUCTURE

STRUCTURE PauseAnalysis
  total_pauses: Number
  average_pause_duration: Number (seconds)
  longest_pause: Number (seconds)
  pause_distribution: Object {short, medium, long}
END STRUCTURE

STRUCTURE SpeechSegment
  text: String
  start_time: Number (seconds)
  end_time: Number (seconds)
  confidence: Number (0-100)
END STRUCTURE
```

**Validation Rules**:
- speaking_speed must be between 50 and 300 words per minute
- clarity_score must be between 0 and 100
- All timestamps must be non-negative and within video duration

### Model 4: SentimentAnalysisData

```pascal
STRUCTURE SentimentAnalysisData
  overall_sentiment: String (POSITIVE | NEGATIVE | NEUTRAL | MIXED)
  sentiment_scores: SentimentScores
  emotional_tone: String
  key_phrases: Array<KeyPhrase>
  entities: Array<Entity>
  sentiment_timeline: Array<SentimentTimepoint>
END STRUCTURE

STRUCTURE SentimentScores
  positive: Number (0-1)
  negative: Number (0-1)
  neutral: Number (0-1)
  mixed: Number (0-1)
END STRUCTURE

STRUCTURE KeyPhrase
  text: String
  score: Number (0-1)
  begin_offset: Number
  end_offset: Number
END STRUCTURE

STRUCTURE Entity
  text: String
  type: String (PERSON | LOCATION | ORGANIZATION | etc.)
  score: Number (0-1)
END STRUCTURE

STRUCTURE SentimentTimepoint
  timestamp: Number (seconds)
  sentiment: String
  confidence: Number (0-1)
END STRUCTURE
```

**Validation Rules**:
- overall_sentiment must be one of: POSITIVE, NEGATIVE, NEUTRAL, MIXED
- All scores must be between 0 and 1
- Sentiment scores should sum to approximately 1.0

### Model 5: AIFeedbackData

```pascal
STRUCTURE AIFeedbackData
  summary: String
  strengths: Array<String>
  weaknesses: Array<String>
  actionable_suggestions: Array<ActionableSuggestion>
  content_optimization_tips: Array<String>
  engagement_strategies: Array<String>
  technical_recommendations: Array<String>
  generated_at: Timestamp
END STRUCTURE

STRUCTURE ActionableSuggestion
  priority: String (HIGH | MEDIUM | LOW)
  category: String (visual | audio | content | engagement)
  suggestion: String
  expected_impact: String
  implementation_difficulty: String (EASY | MEDIUM | HARD)
END STRUCTURE
```

**Validation Rules**:
- priority must be one of: HIGH, MEDIUM, LOW
- category must be one of: visual, audio, content, engagement
- implementation_difficulty must be one of: EASY, MEDIUM, HARD

### Model 6: PerformancePredictions

```pascal
STRUCTURE PerformancePredictions
  predicted_engagement_rate: Number (0-100, percentage)
  predicted_watch_retention: Number (0-100, percentage)
  viral_potential_score: Number (0-100)
  estimated_reach: ReachEstimate
  confidence_level: String (HIGH | MEDIUM | LOW)
  prediction_factors: Array<PredictionFactor>
END STRUCTURE

STRUCTURE ReachEstimate
  min_views: Number
  max_views: Number
  expected_views: Number
END STRUCTURE

STRUCTURE PredictionFactor
  factor: String
  impact: String (POSITIVE | NEGATIVE | NEUTRAL)
  weight: Number (0-1)
  description: String
END STRUCTURE
```

**Validation Rules**:
- All percentage values must be between 0 and 100
- min_views <= expected_views <= max_views
- confidence_level must be one of: HIGH, MEDIUM, LOW
- All weights must be between 0 and 1


## Algorithmic Pseudocode

### Main Video Analysis Algorithm

```pascal
ALGORITHM analyzeVideo(analysis_id, s3_key, creator_id)
INPUT: analysis_id (String), s3_key (String), creator_id (String)
OUTPUT: complete_analysis (VideoAnalysis)

BEGIN
  // Precondition: Video file exists in S3 at s3_key
  ASSERT videoExistsInS3(s3_key) = TRUE
  ASSERT analysisRecordExists(analysis_id) = TRUE
  
  // Step 1: Update status to processing
  updateAnalysisStatus(analysis_id, "processing")
  
  TRY
    // Step 2: Initialize result containers
    visual_results ← NULL
    speech_results ← NULL
    sentiment_results ← NULL
    ai_feedback ← NULL
    predictions ← NULL
    
    // Step 3: Parallel AI service invocations
    PARALLEL BEGIN
      // Visual analysis branch
      SEQUENCE
        visual_results ← performVisualAnalysis(s3_key)
      END SEQUENCE
      
      // Speech analysis branch
      SEQUENCE
        speech_results ← performSpeechAnalysis(s3_key)
        IF speech_results.transcript IS NOT EMPTY THEN
          sentiment_results ← performSentimentAnalysis(speech_results.transcript)
        END IF
      END SEQUENCE
    END PARALLEL
    
    // Step 4: Wait for all parallel operations to complete
    WAIT_FOR_ALL_PARALLEL_OPERATIONS()
    
    // Step 5: Aggregate all analysis data
    aggregated_data ← aggregateAnalysisData(
      visual_results,
      speech_results,
      sentiment_results
    )
    
    // Step 6: Generate AI feedback using Bedrock Nova 2 Lite
    ai_feedback ← generateAIFeedback(aggregated_data)
    
    // Step 7: Calculate performance predictions
    predictions ← calculatePerformancePredictions(aggregated_data, ai_feedback)
    
    // Step 8: Construct complete analysis object
    complete_analysis ← VideoAnalysis {
      analysis_id: analysis_id,
      creator_id: creator_id,
      s3_key: s3_key,
      status: "complete",
      visual_analysis: visual_results,
      speech_analysis: speech_results,
      sentiment_analysis: sentiment_results,
      ai_feedback: ai_feedback,
      predictions: predictions,
      updated_at: getCurrentTimestamp()
    }
    
    // Step 9: Store complete analysis in DynamoDB
    storeAnalysisResults(complete_analysis)
    
    // Step 10: Return success
    RETURN complete_analysis
    
  CATCH error
    // Handle any errors during analysis
    error_message ← formatErrorMessage(error)
    updateAnalysisStatus(analysis_id, "failed", error_message)
    THROW error
  END TRY
END
```

**Preconditions:**
- Video file exists in S3 at the specified s3_key
- Analysis record exists in DynamoDB with status "pending_upload" or "processing"
- Creator has valid permissions to analyze this video
- All AWS AI services (Rekognition, Transcribe, Comprehend, Bedrock) are accessible

**Postconditions:**
- Analysis record status is either "complete" or "failed"
- If complete: All analysis data is stored in DynamoDB
- If failed: Error message is recorded in analysis record
- Video file remains in S3 (not deleted)

**Loop Invariants:** N/A (no loops in main algorithm, parallel operations)

### Visual Analysis Algorithm

```pascal
ALGORITHM performVisualAnalysis(s3_key)
INPUT: s3_key (String)
OUTPUT: visual_analysis (VisualAnalysisData)

BEGIN
  // Precondition: Video file exists in S3
  ASSERT videoExistsInS3(s3_key) = TRUE
  
  // Step 1: Initialize result containers
  faces_detected ← EMPTY_ARRAY
  objects_detected ← EMPTY_ARRAY
  scenes_detected ← EMPTY_ARRAY
  scene_transitions ← EMPTY_ARRAY
  
  // Step 2: Start Rekognition face detection job
  face_job_id ← rekognition.startFaceDetection(s3_key)
  
  // Step 3: Start Rekognition label detection job
  label_job_id ← rekognition.startLabelDetection(s3_key)
  
  // Step 4: Start Rekognition segment detection job
  segment_job_id ← rekognition.startSegmentDetection(s3_key, ["TECHNICAL_CUE", "SHOT"])
  
  // Step 5: Wait for all jobs to complete with polling
  WHILE NOT allJobsComplete(face_job_id, label_job_id, segment_job_id) DO
    WAIT 5 seconds
    checkJobStatuses(face_job_id, label_job_id, segment_job_id)
  END WHILE
  
  // Loop Invariant: At least one job is still processing
  
  // Step 6: Retrieve face detection results
  face_results ← rekognition.getFaceDetection(face_job_id)
  FOR each face_detection IN face_results DO
    face_data ← FaceData {
      timestamp: face_detection.timestamp,
      confidence: face_detection.confidence,
      emotions: face_detection.emotions,
      age_range: face_detection.age_range,
      gender: face_detection.gender
    }
    faces_detected.append(face_data)
  END FOR
  
  // Loop Invariant: All processed faces are valid and have timestamps
  
  // Step 7: Retrieve label detection results (objects and scenes)
  label_results ← rekognition.getLabelDetection(label_job_id)
  FOR each label IN label_results DO
    IF label.category = "Object" THEN
      object_data ← ObjectData {
        name: label.name,
        confidence: label.confidence,
        timestamp: label.timestamp,
        bounding_box: label.bounding_box
      }
      objects_detected.append(object_data)
    ELSE IF label.category = "Scene" THEN
      scene_data ← SceneData {
        scene_type: label.name,
        timestamp_start: label.timestamp_start,
        timestamp_end: label.timestamp_end,
        confidence: label.confidence
      }
      scenes_detected.append(scene_data)
    END IF
  END FOR
  
  // Loop Invariant: All processed labels are categorized correctly
  
  // Step 8: Retrieve segment detection results (scene transitions)
  segment_results ← rekognition.getSegmentDetection(segment_job_id)
  FOR each segment IN segment_results.technical_cues DO
    IF segment.type = "Shot" THEN
      transition_data ← TransitionData {
        timestamp: segment.timestamp,
        transition_type: segment.technical_cue_type,
        confidence: segment.confidence
      }
      scene_transitions.append(transition_data)
    END IF
  END FOR
  
  // Loop Invariant: All transitions have valid timestamps and types
  
  // Step 9: Calculate emotions summary
  emotions_summary ← calculateEmotionsSummary(faces_detected)
  
  // Step 10: Calculate visual quality score
  visual_quality_score ← calculateVisualQualityScore(
    faces_detected,
    objects_detected,
    scenes_detected,
    scene_transitions
  )
  
  // Step 11: Extract dominant colors (simplified)
  dominant_colors ← extractDominantColors(s3_key)
  
  // Step 12: Construct visual analysis result
  visual_analysis ← VisualAnalysisData {
    faces_detected: faces_detected,
    emotions_summary: emotions_summary,
    objects_detected: objects_detected,
    scenes_detected: scenes_detected,
    scene_transitions: scene_transitions,
    visual_quality_score: visual_quality_score,
    dominant_colors: dominant_colors
  }
  
  RETURN visual_analysis
END
```

**Preconditions:**
- Video file exists in S3 at s3_key
- Rekognition service is accessible and has permissions to read from S3
- Video format is supported by Rekognition (MP4, MOV)

**Postconditions:**
- All Rekognition jobs are completed or failed
- Visual analysis data contains valid face, object, scene, and transition data
- All confidence scores are between 0 and 100
- All timestamps are non-negative

**Loop Invariants:**
- Job polling loop: At least one job is still processing until all complete
- Face processing loop: All processed faces have valid timestamps and confidence scores
- Label processing loop: All labels are correctly categorized as objects or scenes
- Segment processing loop: All transitions have valid timestamps

### Speech Analysis Algorithm

```pascal
ALGORITHM performSpeechAnalysis(s3_key)
INPUT: s3_key (String)
OUTPUT: speech_analysis (SpeechAnalysisData)

BEGIN
  // Precondition: Video file exists in S3
  ASSERT videoExistsInS3(s3_key) = TRUE
  
  // Step 1: Start Transcribe job
  transcribe_job_name ← generateUniqueJobName()
  transcribe.startTranscriptionJob(
    job_name: transcribe_job_name,
    media_uri: s3UriFromKey(s3_key),
    media_format: "mp4",
    language_code: "en-US",
    settings: {
      show_speaker_labels: FALSE,
      max_speaker_labels: 1
    }
  )
  
  // Step 2: Poll for transcription job completion
  job_status ← "IN_PROGRESS"
  WHILE job_status = "IN_PROGRESS" DO
    WAIT 10 seconds
    job_status ← transcribe.getTranscriptionJob(transcribe_job_name).status
  END WHILE
  
  // Loop Invariant: Job is still in progress
  
  // Step 3: Check if job completed successfully
  IF job_status ≠ "COMPLETED" THEN
    THROW TranscriptionError("Transcription job failed")
  END IF
  
  // Step 4: Retrieve transcription results
  transcription_result ← transcribe.getTranscriptionJob(transcribe_job_name)
  transcript_uri ← transcription_result.transcript_file_uri
  transcript_data ← downloadTranscriptFromUri(transcript_uri)
  
  // Step 5: Extract transcript text and segments
  transcript ← transcript_data.results.transcripts[0].transcript
  speech_segments ← EMPTY_ARRAY
  
  FOR each item IN transcript_data.results.items DO
    IF item.type = "pronunciation" THEN
      segment ← SpeechSegment {
        text: item.alternatives[0].content,
        start_time: item.start_time,
        end_time: item.end_time,
        confidence: item.alternatives[0].confidence
      }
      speech_segments.append(segment)
    END IF
  END FOR
  
  // Loop Invariant: All processed segments have valid timestamps and confidence
  
  // Step 6: Calculate word count
  words ← splitIntoWords(transcript)
  word_count ← LENGTH(words)
  
  // Step 7: Calculate speaking duration
  IF LENGTH(speech_segments) > 0 THEN
    first_segment ← speech_segments[0]
    last_segment ← speech_segments[LENGTH(speech_segments) - 1]
    speaking_duration ← last_segment.end_time - first_segment.start_time
  ELSE
    speaking_duration ← 0
  END IF
  
  // Step 8: Calculate speaking speed (words per minute)
  IF speaking_duration > 0 THEN
    speaking_speed ← (word_count / speaking_duration) * 60
  ELSE
    speaking_speed ← 0
  END IF
  
  // Step 9: Detect filler words
  filler_words_analysis ← detectFillerWords(transcript, speech_segments)
  
  // Step 10: Analyze pause patterns
  pause_analysis ← analyzePausePatterns(speech_segments)
  
  // Step 11: Calculate clarity score
  clarity_score ← calculateClarityScore(
    speaking_speed,
    filler_words_analysis,
    pause_analysis,
    speech_segments
  )
  
  // Step 12: Construct speech analysis result
  speech_analysis ← SpeechAnalysisData {
    transcript: transcript,
    word_count: word_count,
    speaking_duration: speaking_duration,
    speaking_speed: speaking_speed,
    clarity_score: clarity_score,
    filler_words: filler_words_analysis,
    pause_patterns: pause_analysis,
    speech_segments: speech_segments
  }
  
  RETURN speech_analysis
END
```

**Preconditions:**
- Video file exists in S3 at s3_key
- Transcribe service is accessible and has permissions to read from S3
- Video contains audio track
- Audio language is English (can be extended to other languages)

**Postconditions:**
- Transcription job is completed or failed
- If successful: transcript contains text from audio
- speaking_speed is between 0 and 300 words per minute
- clarity_score is between 0 and 100
- All speech segments have valid timestamps

**Loop Invariants:**
- Job polling loop: Job status is "IN_PROGRESS" until completion
- Segment processing loop: All processed segments have valid timestamps and confidence scores

### Filler Words Detection Algorithm

```pascal
ALGORITHM detectFillerWords(transcript, speech_segments)
INPUT: transcript (String), speech_segments (Array<SpeechSegment>)
OUTPUT: filler_words_analysis (FillerWordsAnalysis)

BEGIN
  // Precondition: transcript is not empty
  ASSERT LENGTH(transcript) > 0
  
  // Step 1: Define filler words to detect
  filler_word_patterns ← [
    "um", "uh", "like", "you know", "so", "actually",
    "basically", "literally", "right", "okay", "well",
    "I mean", "kind of", "sort of"
  ]
  
  // Step 2: Initialize filler word tracking
  filler_words_list ← EMPTY_ARRAY
  total_count ← 0
  
  // Step 3: Search for each filler word pattern
  FOR each pattern IN filler_word_patterns DO
    // Find all occurrences of this filler word
    occurrences ← findAllOccurrences(transcript, pattern)
    
    IF LENGTH(occurrences) > 0 THEN
      // Extract timestamps for each occurrence
      timestamps ← EMPTY_ARRAY
      FOR each occurrence IN occurrences DO
        timestamp ← findTimestampForPosition(occurrence.position, speech_segments)
        timestamps.append(timestamp)
      END FOR
      
      // Create filler word entry
      filler_word ← FillerWord {
        word: pattern,
        count: LENGTH(occurrences),
        timestamps: timestamps
      }
      filler_words_list.append(filler_word)
      total_count ← total_count + LENGTH(occurrences)
    END IF
  END FOR
  
  // Loop Invariant: total_count equals sum of all filler word counts
  
  // Step 4: Calculate filler word rate (per minute)
  speaking_duration_minutes ← calculateSpeakingDuration(speech_segments) / 60
  IF speaking_duration_minutes > 0 THEN
    filler_word_rate ← total_count / speaking_duration_minutes
  ELSE
    filler_word_rate ← 0
  END IF
  
  // Step 5: Calculate impact score (0-100, higher = more negative impact)
  // Impact increases with rate: 0-2/min = low, 2-5/min = medium, 5+/min = high
  IF filler_word_rate < 2 THEN
    impact_score ← filler_word_rate * 10  // 0-20
  ELSE IF filler_word_rate < 5 THEN
    impact_score ← 20 + ((filler_word_rate - 2) * 20)  // 20-80
  ELSE
    impact_score ← MIN(100, 80 + ((filler_word_rate - 5) * 10))  // 80-100
  END IF
  
  // Step 6: Construct filler words analysis
  filler_words_analysis ← FillerWordsAnalysis {
    total_count: total_count,
    filler_words_list: filler_words_list,
    filler_word_rate: filler_word_rate,
    impact_score: impact_score
  }
  
  RETURN filler_words_analysis
END
```

**Preconditions:**
- transcript is not empty
- speech_segments contains valid timestamp data
- All speech segments have start_time and end_time

**Postconditions:**
- total_count equals sum of all individual filler word counts
- filler_word_rate is non-negative
- impact_score is between 0 and 100
- All timestamps in filler_words_list are valid

**Loop Invariants:**
- Pattern search loop: total_count equals sum of all processed filler word counts
- Occurrence loop: All timestamps are extracted from valid speech segments


### Sentiment Analysis Algorithm

```pascal
ALGORITHM performSentimentAnalysis(transcript)
INPUT: transcript (String)
OUTPUT: sentiment_analysis (SentimentAnalysisData)

BEGIN
  // Precondition: transcript is not empty
  ASSERT LENGTH(transcript) > 0
  
  // Step 1: Detect overall sentiment using Comprehend
  sentiment_result ← comprehend.detectSentiment(
    text: transcript,
    language_code: "en"
  )
  
  overall_sentiment ← sentiment_result.sentiment
  sentiment_scores ← SentimentScores {
    positive: sentiment_result.sentiment_score.positive,
    negative: sentiment_result.sentiment_score.negative,
    neutral: sentiment_result.sentiment_score.neutral,
    mixed: sentiment_result.sentiment_score.mixed
  }
  
  // Step 2: Extract key phrases
  key_phrases_result ← comprehend.detectKeyPhrases(
    text: transcript,
    language_code: "en"
  )
  
  key_phrases ← EMPTY_ARRAY
  FOR each phrase IN key_phrases_result.key_phrases DO
    key_phrase ← KeyPhrase {
      text: phrase.text,
      score: phrase.score,
      begin_offset: phrase.begin_offset,
      end_offset: phrase.end_offset
    }
    key_phrases.append(key_phrase)
  END FOR
  
  // Loop Invariant: All key phrases have valid scores between 0 and 1
  
  // Step 3: Detect entities
  entities_result ← comprehend.detectEntities(
    text: transcript,
    language_code: "en"
  )
  
  entities ← EMPTY_ARRAY
  FOR each entity IN entities_result.entities DO
    entity_data ← Entity {
      text: entity.text,
      type: entity.type,
      score: entity.score
    }
    entities.append(entity_data)
  END FOR
  
  // Loop Invariant: All entities have valid scores between 0 and 1
  
  // Step 4: Analyze sentiment timeline (split transcript into segments)
  sentiment_timeline ← EMPTY_ARRAY
  sentences ← splitIntoSentences(transcript)
  current_time ← 0
  estimated_duration_per_sentence ← estimateDurationPerSentence(transcript)
  
  FOR each sentence IN sentences DO
    IF LENGTH(sentence) > 10 THEN  // Skip very short sentences
      sentence_sentiment ← comprehend.detectSentiment(
        text: sentence,
        language_code: "en"
      )
      
      timepoint ← SentimentTimepoint {
        timestamp: current_time,
        sentiment: sentence_sentiment.sentiment,
        confidence: getMaxScore(sentence_sentiment.sentiment_score)
      }
      sentiment_timeline.append(timepoint)
    END IF
    
    current_time ← current_time + estimated_duration_per_sentence
  END FOR
  
  // Loop Invariant: All timepoints have valid timestamps and confidence scores
  
  // Step 5: Determine emotional tone
  emotional_tone ← determineEmotionalTone(overall_sentiment, sentiment_scores)
  
  // Step 6: Construct sentiment analysis result
  sentiment_analysis ← SentimentAnalysisData {
    overall_sentiment: overall_sentiment,
    sentiment_scores: sentiment_scores,
    emotional_tone: emotional_tone,
    key_phrases: key_phrases,
    entities: entities,
    sentiment_timeline: sentiment_timeline
  }
  
  RETURN sentiment_analysis
END
```

**Preconditions:**
- transcript is not empty (minimum 10 characters)
- Comprehend service is accessible
- Text language is English

**Postconditions:**
- overall_sentiment is one of: POSITIVE, NEGATIVE, NEUTRAL, MIXED
- All sentiment scores are between 0 and 1
- Sentiment scores sum to approximately 1.0
- All key phrases and entities have valid scores

**Loop Invariants:**
- Key phrase loop: All processed phrases have scores between 0 and 1
- Entity loop: All processed entities have scores between 0 and 1
- Sentiment timeline loop: All timepoints have valid timestamps and confidence scores

### AI Feedback Generation Algorithm

```pascal
ALGORITHM generateAIFeedback(aggregated_data)
INPUT: aggregated_data (Object containing visual, speech, sentiment analysis)
OUTPUT: ai_feedback (AIFeedbackData)

BEGIN
  // Precondition: aggregated_data contains all required analysis results
  ASSERT aggregated_data.visual_analysis IS NOT NULL
  ASSERT aggregated_data.speech_analysis IS NOT NULL
  ASSERT aggregated_data.sentiment_analysis IS NOT NULL
  
  // Step 1: Construct comprehensive prompt for Bedrock Nova 2 Lite
  prompt ← buildFeedbackPrompt(aggregated_data)
  
  // Step 2: Invoke Bedrock Nova 2 Lite
  bedrock_request ← {
    modelId: "us.amazon.nova-lite-v1:0",
    body: {
      messages: [
        {
          role: "user",
          content: [{ text: prompt }]
        }
      ],
      inferenceConfig: {
        max_new_tokens: 2000,
        temperature: 0.7,
        top_p: 0.9
      }
    }
  }
  
  bedrock_response ← bedrock.invokeModel(bedrock_request)
  response_body ← parseBedrockResponse(bedrock_response)
  ai_text ← response_body.output.message.content[0].text
  
  // Step 3: Parse AI response (expecting structured JSON)
  TRY
    parsed_feedback ← parseJSON(ai_text)
  CATCH json_error
    // If JSON parsing fails, extract structured data from text
    parsed_feedback ← extractStructuredDataFromText(ai_text)
  END TRY
  
  // Step 4: Validate and structure feedback
  summary ← parsed_feedback.summary OR generateDefaultSummary(aggregated_data)
  strengths ← parsed_feedback.strengths OR EMPTY_ARRAY
  weaknesses ← parsed_feedback.weaknesses OR EMPTY_ARRAY
  raw_suggestions ← parsed_feedback.suggestions OR EMPTY_ARRAY
  
  // Step 5: Convert suggestions to actionable format with priorities
  actionable_suggestions ← EMPTY_ARRAY
  FOR each suggestion IN raw_suggestions DO
    priority ← determinePriority(suggestion, aggregated_data)
    category ← categorizesuggestion(suggestion)
    expected_impact ← estimateImpact(suggestion, aggregated_data)
    difficulty ← estimateDifficulty(suggestion)
    
    actionable_suggestion ← ActionableSuggestion {
      priority: priority,
      category: category,
      suggestion: suggestion.text,
      expected_impact: expected_impact,
      implementation_difficulty: difficulty
    }
    actionable_suggestions.append(actionable_suggestion)
  END FOR
  
  // Loop Invariant: All suggestions have valid priority, category, and difficulty
  
  // Step 6: Sort suggestions by priority (HIGH > MEDIUM > LOW)
  actionable_suggestions ← sortByPriority(actionable_suggestions)
  
  // Step 7: Generate content optimization tips
  content_optimization_tips ← generateOptimizationTips(aggregated_data)
  
  // Step 8: Generate engagement strategies
  engagement_strategies ← generateEngagementStrategies(aggregated_data)
  
  // Step 9: Generate technical recommendations
  technical_recommendations ← generateTechnicalRecommendations(aggregated_data)
  
  // Step 10: Construct AI feedback result
  ai_feedback ← AIFeedbackData {
    summary: summary,
    strengths: strengths,
    weaknesses: weaknesses,
    actionable_suggestions: actionable_suggestions,
    content_optimization_tips: content_optimization_tips,
    engagement_strategies: engagement_strategies,
    technical_recommendations: technical_recommendations,
    generated_at: getCurrentTimestamp()
  }
  
  RETURN ai_feedback
END
```

**Preconditions:**
- aggregated_data contains valid visual, speech, and sentiment analysis results
- Bedrock Nova 2 Lite service is accessible
- All analysis data structures are properly formatted

**Postconditions:**
- ai_feedback contains structured, actionable suggestions
- All suggestions have valid priority levels (HIGH, MEDIUM, LOW)
- All suggestions have valid categories (visual, audio, content, engagement)
- Suggestions are sorted by priority

**Loop Invariants:**
- Suggestion processing loop: All processed suggestions have valid priority, category, and difficulty values

### Performance Prediction Algorithm

```pascal
ALGORITHM calculatePerformancePredictions(aggregated_data, ai_feedback)
INPUT: aggregated_data (Object), ai_feedback (AIFeedbackData)
OUTPUT: predictions (PerformancePredictions)

BEGIN
  // Precondition: aggregated_data and ai_feedback are not null
  ASSERT aggregated_data IS NOT NULL
  ASSERT ai_feedback IS NOT NULL
  
  // Step 1: Initialize prediction factors
  prediction_factors ← EMPTY_ARRAY
  total_weight ← 0
  weighted_score ← 0
  
  // Step 2: Analyze visual quality factor
  visual_score ← aggregated_data.visual_analysis.visual_quality_score
  visual_factor ← PredictionFactor {
    factor: "Visual Quality",
    impact: determineImpact(visual_score, 70),  // Threshold: 70
    weight: 0.25,
    description: formatVisualQualityDescription(visual_score)
  }
  prediction_factors.append(visual_factor)
  weighted_score ← weighted_score + (visual_score * 0.25)
  total_weight ← total_weight + 0.25
  
  // Step 3: Analyze speech clarity factor
  clarity_score ← aggregated_data.speech_analysis.clarity_score
  speech_factor ← PredictionFactor {
    factor: "Speech Clarity",
    impact: determineImpact(clarity_score, 75),  // Threshold: 75
    weight: 0.20,
    description: formatSpeechClarityDescription(clarity_score)
  }
  prediction_factors.append(speech_factor)
  weighted_score ← weighted_score + (clarity_score * 0.20)
  total_weight ← total_weight + 0.20
  
  // Step 4: Analyze sentiment factor
  sentiment_score ← calculateSentimentScore(aggregated_data.sentiment_analysis)
  sentiment_factor ← PredictionFactor {
    factor: "Content Sentiment",
    impact: determineImpact(sentiment_score, 60),  // Threshold: 60
    weight: 0.15,
    description: formatSentimentDescription(sentiment_score)
  }
  prediction_factors.append(sentiment_factor)
  weighted_score ← weighted_score + (sentiment_score * 0.15)
  total_weight ← total_weight + 0.15
  
  // Step 5: Analyze emotional engagement factor
  emotion_score ← calculateEmotionalEngagementScore(aggregated_data.visual_analysis)
  emotion_factor ← PredictionFactor {
    factor: "Emotional Engagement",
    impact: determineImpact(emotion_score, 65),  // Threshold: 65
    weight: 0.20,
    description: formatEmotionDescription(emotion_score)
  }
  prediction_factors.append(emotion_factor)
  weighted_score ← weighted_score + (emotion_score * 0.20)
  total_weight ← total_weight + 0.20
  
  // Step 6: Analyze pacing factor
  pacing_score ← calculatePacingScore(aggregated_data)
  pacing_factor ← PredictionFactor {
    factor: "Content Pacing",
    impact: determineImpact(pacing_score, 70),  // Threshold: 70
    weight: 0.20,
    description: formatPacingDescription(pacing_score)
  }
  prediction_factors.append(pacing_factor)
  weighted_score ← weighted_score + (pacing_score * 0.20)
  total_weight ← total_weight + 0.20
  
  // Loop Invariant: total_weight equals sum of all factor weights (should be 1.0)
  ASSERT ABS(total_weight - 1.0) < 0.01
  
  // Step 7: Calculate predicted engagement rate
  // Base engagement rate adjusted by weighted score
  base_engagement_rate ← 5.0  // 5% baseline
  predicted_engagement_rate ← base_engagement_rate * (weighted_score / 50)
  predicted_engagement_rate ← CLAMP(predicted_engagement_rate, 1.0, 15.0)
  
  // Step 8: Calculate predicted watch retention
  // Retention based on pacing, clarity, and emotional engagement
  retention_factors ← (pacing_score + clarity_score + emotion_score) / 3
  predicted_watch_retention ← 40 + (retention_factors * 0.5)
  predicted_watch_retention ← CLAMP(predicted_watch_retention, 30.0, 90.0)
  
  // Step 9: Calculate viral potential score
  // Viral potential based on emotional engagement, visual quality, and sentiment
  viral_components ← (emotion_score * 0.4) + (visual_score * 0.3) + (sentiment_score * 0.3)
  viral_potential_score ← viral_components
  viral_potential_score ← CLAMP(viral_potential_score, 0.0, 100.0)
  
  // Step 10: Estimate reach based on overall score
  base_reach ← 1000  // Minimum expected views
  reach_multiplier ← weighted_score / 20
  expected_views ← base_reach * reach_multiplier
  min_views ← expected_views * 0.5
  max_views ← expected_views * 2.0
  
  reach_estimate ← ReachEstimate {
    min_views: ROUND(min_views),
    max_views: ROUND(max_views),
    expected_views: ROUND(expected_views)
  }
  
  // Step 11: Determine confidence level
  // High confidence if all factors are consistent (low variance)
  factor_scores ← [visual_score, clarity_score, sentiment_score, emotion_score, pacing_score]
  score_variance ← calculateVariance(factor_scores)
  
  IF score_variance < 100 THEN
    confidence_level ← "HIGH"
  ELSE IF score_variance < 300 THEN
    confidence_level ← "MEDIUM"
  ELSE
    confidence_level ← "LOW"
  END IF
  
  // Step 12: Construct predictions result
  predictions ← PerformancePredictions {
    predicted_engagement_rate: ROUND(predicted_engagement_rate, 2),
    predicted_watch_retention: ROUND(predicted_watch_retention, 2),
    viral_potential_score: ROUND(viral_potential_score, 2),
    estimated_reach: reach_estimate,
    confidence_level: confidence_level,
    prediction_factors: prediction_factors
  }
  
  RETURN predictions
END
```

**Preconditions:**
- aggregated_data contains valid visual, speech, and sentiment analysis
- ai_feedback contains valid feedback data
- All analysis scores are between 0 and 100

**Postconditions:**
- predicted_engagement_rate is between 1.0 and 15.0
- predicted_watch_retention is between 30.0 and 90.0
- viral_potential_score is between 0.0 and 100.0
- min_views <= expected_views <= max_views
- Sum of all prediction factor weights equals 1.0
- confidence_level is one of: HIGH, MEDIUM, LOW

**Loop Invariants:**
- Factor accumulation: total_weight equals sum of all processed factor weights
- All factor weights are between 0 and 1

### Helper Algorithm: Build Feedback Prompt

```pascal
ALGORITHM buildFeedbackPrompt(aggregated_data)
INPUT: aggregated_data (Object)
OUTPUT: prompt (String)

BEGIN
  // Extract key metrics
  visual_quality ← aggregated_data.visual_analysis.visual_quality_score
  face_count ← LENGTH(aggregated_data.visual_analysis.faces_detected)
  dominant_emotion ← aggregated_data.visual_analysis.emotions_summary.dominant_emotion
  
  speaking_speed ← aggregated_data.speech_analysis.speaking_speed
  clarity_score ← aggregated_data.speech_analysis.clarity_score
  filler_word_rate ← aggregated_data.speech_analysis.filler_words.filler_word_rate
  
  overall_sentiment ← aggregated_data.sentiment_analysis.overall_sentiment
  positive_score ← aggregated_data.sentiment_analysis.sentiment_scores.positive
  
  // Construct structured prompt
  prompt ← "You are an expert video content analyst. Analyze this pre-upload video and provide comprehensive feedback.\n\n"
  
  prompt ← prompt + "VISUAL ANALYSIS:\n"
  prompt ← prompt + "- Visual Quality Score: " + visual_quality + "/100\n"
  prompt ← prompt + "- Faces Detected: " + face_count + "\n"
  prompt ← prompt + "- Dominant Emotion: " + dominant_emotion + "\n"
  prompt ← prompt + "- Scene Transitions: " + LENGTH(aggregated_data.visual_analysis.scene_transitions) + "\n\n"
  
  prompt ← prompt + "SPEECH ANALYSIS:\n"
  prompt ← prompt + "- Speaking Speed: " + speaking_speed + " words/minute\n"
  prompt ← prompt + "- Clarity Score: " + clarity_score + "/100\n"
  prompt ← prompt + "- Filler Words Rate: " + filler_word_rate + " per minute\n"
  prompt ← prompt + "- Transcript: " + aggregated_data.speech_analysis.transcript + "\n\n"
  
  prompt ← prompt + "SENTIMENT ANALYSIS:\n"
  prompt ← prompt + "- Overall Sentiment: " + overall_sentiment + "\n"
  prompt ← prompt + "- Positive Score: " + (positive_score * 100) + "%\n"
  prompt ← prompt + "- Key Phrases: " + formatKeyPhrases(aggregated_data.sentiment_analysis.key_phrases) + "\n\n"
  
  prompt ← prompt + "Provide your analysis in the following JSON format:\n"
  prompt ← prompt + "{\n"
  prompt ← prompt + '  "summary": "Brief overall assessment",\n'
  prompt ← prompt + '  "strengths": ["strength1", "strength2", "strength3"],\n'
  prompt ← prompt + '  "weaknesses": ["weakness1", "weakness2", "weakness3"],\n'
  prompt ← prompt + '  "suggestions": [\n'
  prompt ← prompt + '    {"text": "suggestion1", "category": "visual|audio|content|engagement"},\n'
  prompt ← prompt + '    {"text": "suggestion2", "category": "visual|audio|content|engagement"}\n'
  prompt ← prompt + '  ]\n'
  prompt ← prompt + "}\n"
  
  RETURN prompt
END
```

**Preconditions:**
- aggregated_data contains all required analysis fields
- All numeric scores are valid numbers

**Postconditions:**
- prompt is a non-empty string
- prompt contains all key metrics formatted correctly
- prompt includes JSON format instructions


## Key Functions with Formal Specifications

### Function 1: generateUploadUrl()

```pascal
FUNCTION generateUploadUrl(creator_id, filename, content_type)
  INPUT: creator_id (String), filename (String), content_type (String)
  OUTPUT: {upload_url, analysis_id, expires_in}
```

**Preconditions:**
- creator_id is non-empty and exists in creators table
- filename is non-empty and has valid extension (.mp4, .mov, .avi)
- content_type is one of: video/mp4, video/quicktime, video/x-msvideo

**Postconditions:**
- Returns valid presigned S3 URL with 15-minute expiration
- analysis_id is unique UUID v4
- Analysis record created in DynamoDB with status "pending_upload"
- upload_url is accessible and allows PUT operations

**Loop Invariants:** N/A (no loops)

### Function 2: orchestrateVideoAnalysis()

```pascal
FUNCTION orchestrateVideoAnalysis(analysis_id, s3_key, creator_id)
  INPUT: analysis_id (String), s3_key (String), creator_id (String)
  OUTPUT: {status, message}
```

**Preconditions:**
- analysis_id exists in DynamoDB
- Video file exists at s3_key in S3 bucket
- creator_id matches the creator_id in analysis record
- Analysis status is "pending_upload" or "processing"

**Postconditions:**
- Analysis status is updated to "complete" or "failed"
- If complete: All analysis data is stored in DynamoDB
- If failed: Error message is recorded
- All AWS AI service jobs are completed or cleaned up

**Loop Invariants:**
- Job polling loops: At least one job is still processing until all complete
- All intermediate results maintain data integrity

### Function 3: getAnalysisResults()

```pascal
FUNCTION getAnalysisResults(analysis_id, creator_id)
  INPUT: analysis_id (String), creator_id (String)
  OUTPUT: {status, analysis_data}
```

**Preconditions:**
- analysis_id is valid UUID v4
- creator_id is non-empty

**Postconditions:**
- Returns analysis record if it exists and creator_id matches
- Returns 404 error if analysis_id not found
- Returns 403 error if creator_id doesn't match
- status field accurately reflects current analysis state

**Loop Invariants:** N/A (no loops)

### Function 4: detectFillerWords()

```pascal
FUNCTION detectFillerWords(transcript, speech_segments)
  INPUT: transcript (String), speech_segments (Array<SpeechSegment>)
  OUTPUT: FillerWordsAnalysis
```

**Preconditions:**
- transcript is non-empty string
- speech_segments is non-empty array with valid timestamps
- All speech segments have start_time < end_time

**Postconditions:**
- total_count equals sum of all individual filler word counts
- filler_word_rate is non-negative
- impact_score is between 0 and 100
- All timestamps in result are within video duration

**Loop Invariants:**
- Pattern search loop: total_count equals sum of all processed filler word counts
- All processed filler words have valid timestamps

### Function 5: calculatePerformancePredictions()

```pascal
FUNCTION calculatePerformancePredictions(aggregated_data, ai_feedback)
  INPUT: aggregated_data (Object), ai_feedback (AIFeedbackData)
  OUTPUT: PerformancePredictions
```

**Preconditions:**
- aggregated_data contains valid visual, speech, and sentiment analysis
- All analysis scores are between 0 and 100
- ai_feedback contains valid feedback data

**Postconditions:**
- predicted_engagement_rate is between 1.0 and 15.0
- predicted_watch_retention is between 30.0 and 90.0
- viral_potential_score is between 0.0 and 100.0
- min_views <= expected_views <= max_views
- Sum of all prediction factor weights equals 1.0 ± 0.01
- confidence_level is one of: HIGH, MEDIUM, LOW

**Loop Invariants:**
- Factor accumulation: total_weight equals sum of all processed factor weights

## Example Usage

### Example 1: Complete Video Analysis Workflow

```pascal
SEQUENCE
  // Step 1: Creator selects video file
  video_file ← selectFile("my_video.mp4")
  creator_id ← getCurrentUser().id
  
  // Step 2: Request upload URL
  upload_response ← generateUploadUrl(
    creator_id: creator_id,
    filename: video_file.name,
    content_type: "video/mp4"
  )
  
  analysis_id ← upload_response.analysis_id
  upload_url ← upload_response.upload_url
  
  // Step 3: Upload video to S3
  uploadToS3(upload_url, video_file)
  
  // Step 4: Trigger analysis
  analysis_response ← orchestrateVideoAnalysis(
    analysis_id: analysis_id,
    s3_key: extractS3KeyFromUrl(upload_url),
    creator_id: creator_id
  )
  
  // Step 5: Poll for results
  status ← "processing"
  WHILE status = "processing" DO
    WAIT 5 seconds
    results ← getAnalysisResults(analysis_id, creator_id)
    status ← results.status
  END WHILE
  
  // Step 6: Display results
  IF status = "complete" THEN
    displayDashboard(results.analysis_data)
  ELSE
    displayError(results.error_message)
  END IF
END SEQUENCE
```

### Example 2: Visual Analysis Only

```pascal
SEQUENCE
  s3_key ← "videos/creator123/video456.mp4"
  
  // Perform visual analysis
  visual_results ← performVisualAnalysis(s3_key)
  
  // Display visual metrics
  DISPLAY "Visual Quality Score: " + visual_results.visual_quality_score
  DISPLAY "Faces Detected: " + LENGTH(visual_results.faces_detected)
  DISPLAY "Dominant Emotion: " + visual_results.emotions_summary.dominant_emotion
  DISPLAY "Scene Transitions: " + LENGTH(visual_results.scene_transitions)
  
  // Analyze face emotions
  FOR each face IN visual_results.faces_detected DO
    DISPLAY "Face at " + face.timestamp + "s: " + face.emotions.dominant
  END FOR
END SEQUENCE
```

### Example 3: Speech Analysis with Filler Word Detection

```pascal
SEQUENCE
  s3_key ← "videos/creator123/video456.mp4"
  
  // Perform speech analysis
  speech_results ← performSpeechAnalysis(s3_key)
  
  // Display speech metrics
  DISPLAY "Transcript: " + speech_results.transcript
  DISPLAY "Speaking Speed: " + speech_results.speaking_speed + " words/min"
  DISPLAY "Clarity Score: " + speech_results.clarity_score + "/100"
  
  // Analyze filler words
  filler_words ← speech_results.filler_words
  DISPLAY "Total Filler Words: " + filler_words.total_count
  DISPLAY "Filler Word Rate: " + filler_words.filler_word_rate + " per minute"
  DISPLAY "Impact Score: " + filler_words.impact_score + "/100"
  
  // List most common filler words
  FOR each filler_word IN filler_words.filler_words_list DO
    IF filler_word.count > 5 THEN
      DISPLAY "- '" + filler_word.word + "': " + filler_word.count + " times"
    END IF
  END FOR
END SEQUENCE
```

### Example 4: Performance Prediction

```pascal
SEQUENCE
  // Assume we have aggregated analysis data
  aggregated_data ← {
    visual_analysis: visual_results,
    speech_analysis: speech_results,
    sentiment_analysis: sentiment_results
  }
  
  // Generate AI feedback
  ai_feedback ← generateAIFeedback(aggregated_data)
  
  // Calculate predictions
  predictions ← calculatePerformancePredictions(aggregated_data, ai_feedback)
  
  // Display predictions
  DISPLAY "Predicted Engagement Rate: " + predictions.predicted_engagement_rate + "%"
  DISPLAY "Predicted Watch Retention: " + predictions.predicted_watch_retention + "%"
  DISPLAY "Viral Potential Score: " + predictions.viral_potential_score + "/100"
  DISPLAY "Estimated Reach: " + predictions.estimated_reach.min_views + " - " + predictions.estimated_reach.max_views + " views"
  DISPLAY "Confidence Level: " + predictions.confidence_level
  
  // Display prediction factors
  FOR each factor IN predictions.prediction_factors DO
    DISPLAY "- " + factor.factor + ": " + factor.impact + " (weight: " + factor.weight + ")"
  END FOR
END SEQUENCE
```

## Correctness Properties

### Property 1: Analysis Status Consistency
```pascal
PROPERTY analysisStatusConsistency
  FORALL analysis IN VideoAnalysis:
    (analysis.status = "complete") IMPLIES (
      analysis.visual_analysis IS NOT NULL AND
      analysis.speech_analysis IS NOT NULL AND
      analysis.sentiment_analysis IS NOT NULL AND
      analysis.ai_feedback IS NOT NULL AND
      analysis.predictions IS NOT NULL
    )
```

### Property 2: Timestamp Validity
```pascal
PROPERTY timestampValidity
  FORALL analysis IN VideoAnalysis:
    FORALL face IN analysis.visual_analysis.faces_detected:
      face.timestamp >= 0 AND face.timestamp <= video_duration
    AND
    FORALL segment IN analysis.speech_analysis.speech_segments:
      segment.start_time >= 0 AND
      segment.end_time > segment.start_time AND
      segment.end_time <= video_duration
```

### Property 3: Score Range Validity
```pascal
PROPERTY scoreRangeValidity
  FORALL analysis IN VideoAnalysis:
    (analysis.visual_analysis.visual_quality_score >= 0 AND
     analysis.visual_analysis.visual_quality_score <= 100) AND
    (analysis.speech_analysis.clarity_score >= 0 AND
     analysis.speech_analysis.clarity_score <= 100) AND
    (analysis.predictions.predicted_engagement_rate >= 1.0 AND
     analysis.predictions.predicted_engagement_rate <= 15.0) AND
    (analysis.predictions.predicted_watch_retention >= 30.0 AND
     analysis.predictions.predicted_watch_retention <= 90.0) AND
    (analysis.predictions.viral_potential_score >= 0.0 AND
     analysis.predictions.viral_potential_score <= 100.0)
```

### Property 4: Prediction Factor Weight Sum
```pascal
PROPERTY predictionFactorWeightSum
  FORALL predictions IN PerformancePredictions:
    LET total_weight = SUM(factor.weight FOR factor IN predictions.prediction_factors)
    IN ABS(total_weight - 1.0) < 0.01
```

### Property 5: Filler Word Count Consistency
```pascal
PROPERTY fillerWordCountConsistency
  FORALL filler_analysis IN FillerWordsAnalysis:
    filler_analysis.total_count = SUM(fw.count FOR fw IN filler_analysis.filler_words_list)
```

### Property 6: Sentiment Score Sum
```pascal
PROPERTY sentimentScoreSum
  FORALL sentiment IN SentimentAnalysisData:
    LET score_sum = sentiment.sentiment_scores.positive +
                    sentiment.sentiment_scores.negative +
                    sentiment.sentiment_scores.neutral +
                    sentiment.sentiment_scores.mixed
    IN ABS(score_sum - 1.0) < 0.1
```

### Property 7: Reach Estimate Ordering
```pascal
PROPERTY reachEstimateOrdering
  FORALL predictions IN PerformancePredictions:
    predictions.estimated_reach.min_views <= 
    predictions.estimated_reach.expected_views AND
    predictions.estimated_reach.expected_views <= 
    predictions.estimated_reach.max_views
```

### Property 8: Creator Ownership
```pascal
PROPERTY creatorOwnership
  FORALL analysis IN VideoAnalysis:
    FORALL request TO getAnalysisResults(analysis.analysis_id, requester_id):
      (request succeeds) IMPLIES (requester_id = analysis.creator_id)
```

### Property 9: Analysis Idempotency
```pascal
PROPERTY analysisIdempotency
  FORALL analysis_id, s3_key, creator_id:
    LET result1 = orchestrateVideoAnalysis(analysis_id, s3_key, creator_id)
    LET result2 = orchestrateVideoAnalysis(analysis_id, s3_key, creator_id)
    IN (result1.status = "complete") IMPLIES (result2.status = "complete" OR result2.status = "already_complete")
```

### Property 10: File Format Validation
```pascal
PROPERTY fileFormatValidation
  FORALL request TO generateUploadUrl(creator_id, filename, content_type):
    (request succeeds) IMPLIES (
      content_type IN ["video/mp4", "video/quicktime", "video/x-msvideo"] AND
      filename ENDS_WITH (".mp4" OR ".mov" OR ".avi")
    )
```

## Error Handling

### Error Scenario 1: Video Upload Failure

**Condition**: Video upload to S3 fails or times out
**Response**: 
- Return error to client with retry instructions
- Keep analysis record in "pending_upload" status
- Allow client to retry upload with same presigned URL (if not expired)
**Recovery**: 
- Client can request new upload URL if presigned URL expired
- Analysis record can be reused with new upload

### Error Scenario 2: Rekognition Service Failure

**Condition**: Rekognition API returns error or times out
**Response**:
- Log error details with analysis_id
- Retry up to 3 times with exponential backoff
- If all retries fail, mark analysis as "failed"
- Store error message in analysis record
**Recovery**:
- Client can trigger new analysis for same video
- System can implement automatic retry queue for failed analyses

### Error Scenario 3: Transcribe Job Failure

**Condition**: Transcribe job fails (e.g., no audio track, unsupported format)
**Response**:
- Continue with visual and sentiment analysis
- Mark speech_analysis as null or empty
- Add warning to analysis results
- Generate AI feedback without speech data
**Recovery**:
- Analysis completes with partial results
- Client is notified that speech analysis was unavailable

### Error Scenario 4: Bedrock Rate Limiting

**Condition**: Bedrock API returns ThrottlingException
**Response**:
- Implement exponential backoff retry (2^attempt seconds)
- Retry up to 5 times
- If all retries fail, use fallback feedback generation
**Recovery**:
- Fallback: Generate basic feedback from analysis metrics without AI
- Mark feedback as "generated_without_ai" flag

### Error Scenario 5: Invalid Video Format

**Condition**: User attempts to upload unsupported video format
**Response**:
- Validate file extension and content_type before generating upload URL
- Return 400 Bad Request with clear error message
- List supported formats in error response
**Recovery**:
- Client prompts user to convert video to supported format
- No analysis record created

### Error Scenario 6: Analysis Timeout

**Condition**: Analysis takes longer than maximum allowed time (15 minutes)
**Response**:
- Mark analysis as "failed" with timeout error
- Clean up any running AWS service jobs
- Store partial results if available
**Recovery**:
- Client can trigger new analysis
- System can implement longer timeout for large videos

### Error Scenario 7: DynamoDB Write Failure

**Condition**: DynamoDB write operation fails
**Response**:
- Retry write operation up to 3 times
- If all retries fail, log error and return 500 error
- Analysis results are lost (not stored)
**Recovery**:
- Client can trigger new analysis
- Implement dead letter queue for failed writes

### Error Scenario 8: Insufficient Permissions

**Condition**: Lambda lacks permissions for AWS service
**Response**:
- Return 500 Internal Server Error
- Log detailed permission error
- Alert system administrators
**Recovery**:
- System administrator updates IAM role permissions
- Client retries analysis after fix


## Testing Strategy

### Unit Testing Approach

Each component and algorithm will be tested in isolation with comprehensive unit tests:

**Lambda Functions:**
- Test generateUploadUrl with valid and invalid inputs
- Test orchestrateVideoAnalysis with mocked AWS service responses
- Test getAnalysisResults with various analysis states
- Verify error handling for all edge cases
- Test CORS headers in all responses

**Analysis Algorithms:**
- Test performVisualAnalysis with sample Rekognition responses
- Test performSpeechAnalysis with sample Transcribe responses
- Test performSentimentAnalysis with sample Comprehend responses
- Test detectFillerWords with various transcript samples
- Test calculatePerformancePredictions with different score combinations

**Helper Functions:**
- Test buildFeedbackPrompt with various aggregated data
- Test determineImpact with different score thresholds
- Test calculateVariance with different score arrays
- Test all validation functions

**Coverage Goals:**
- Minimum 80% code coverage
- 100% coverage for critical paths (analysis orchestration, error handling)
- All error scenarios must have corresponding tests

### Property-Based Testing Approach

Property-based tests will verify correctness properties hold for all inputs:

**Property Test Library**: fast-check (JavaScript/TypeScript) or Hypothesis (Python)

**Properties to Test:**

1. **Score Range Property**: All scores remain within valid ranges
   - Generate random analysis data
   - Verify all scores are within specified bounds (0-100, 0-1, etc.)

2. **Timestamp Ordering Property**: All timestamps are properly ordered
   - Generate random speech segments
   - Verify start_time < end_time for all segments
   - Verify all timestamps are non-negative

3. **Weight Sum Property**: Prediction factor weights sum to 1.0
   - Generate random prediction factors
   - Verify sum of weights equals 1.0 ± 0.01

4. **Filler Word Count Property**: Total count equals sum of individual counts
   - Generate random filler word lists
   - Verify total_count equals sum of all filler_word.count

5. **Idempotency Property**: Multiple analyses of same video produce consistent results
   - Run analysis multiple times on same video
   - Verify core metrics remain consistent (within tolerance)

6. **Reach Estimate Property**: min <= expected <= max
   - Generate random prediction data
   - Verify reach estimate ordering

### Integration Testing Approach

Integration tests will verify end-to-end workflows with real AWS services:

**Test Scenarios:**

1. **Complete Analysis Workflow**
   - Upload test video to S3
   - Trigger analysis
   - Poll for results
   - Verify all analysis components are present
   - Verify analysis status transitions correctly

2. **Parallel Service Invocation**
   - Verify Rekognition, Transcribe, and Comprehend run in parallel
   - Measure total execution time
   - Verify no race conditions in result aggregation

3. **Error Recovery**
   - Simulate service failures
   - Verify proper error handling and status updates
   - Verify partial results are handled correctly

4. **Large Video Handling**
   - Test with videos of various sizes (10MB, 100MB, 500MB)
   - Verify timeout handling
   - Verify memory usage remains within Lambda limits

5. **Concurrent Analysis**
   - Trigger multiple analyses simultaneously
   - Verify no resource conflicts
   - Verify all analyses complete successfully

**Test Environment:**
- Use dedicated test AWS account or isolated resources
- Use test videos with known characteristics
- Mock Bedrock responses for consistent AI feedback testing

## Performance Considerations

### Lambda Function Optimization

**Memory Allocation:**
- Upload URL Generator: 256 MB (lightweight operation)
- Analysis Orchestrator: 3008 MB (handles multiple AI service calls and data aggregation)
- Results Retrieval: 512 MB (simple DynamoDB query)

**Timeout Configuration:**
- Upload URL Generator: 30 seconds
- Analysis Orchestrator: 15 minutes (maximum Lambda timeout)
- Results Retrieval: 30 seconds

**Cold Start Mitigation:**
- Use provisioned concurrency for Analysis Orchestrator during peak hours
- Minimize dependencies in Lambda packages
- Use Lambda layers for shared dependencies

### Parallel Processing

**AI Service Invocation:**
- Rekognition face detection, label detection, and segment detection run in parallel
- Transcribe job runs in parallel with Rekognition jobs
- Comprehend analysis runs after Transcribe completes (depends on transcript)
- Total analysis time: ~5-10 minutes for typical video (depends on video length)

**Optimization Strategies:**
- Use Promise.all() or asyncio.gather() for parallel operations
- Implement efficient polling with exponential backoff
- Cache intermediate results to avoid recomputation

### DynamoDB Performance

**Table Design:**
- Primary Key: analysis_id (UUID)
- Sort Key: creator_id
- GSI: creator_id-created_at-index for querying creator's analysis history
- On-demand billing mode for unpredictable traffic

**Query Optimization:**
- Use consistent reads only when necessary
- Implement pagination for large result sets
- Use projection expressions to retrieve only needed attributes

### S3 Performance

**Upload Optimization:**
- Use presigned URLs for direct client-to-S3 uploads (bypasses Lambda)
- Enable S3 Transfer Acceleration for faster uploads
- Use multipart upload for large videos (>100MB)

**Storage Optimization:**
- Implement lifecycle policy to move videos to Glacier after 30 days
- Delete videos after 90 days (or when creator confirms deletion)
- Use S3 Intelligent-Tiering for cost optimization

### Bedrock Performance

**Request Optimization:**
- Use Nova 2 Lite model for fast inference (lower latency than larger models)
- Implement request batching where possible
- Cache AI feedback for identical analysis results

**Cost Optimization:**
- Limit max_new_tokens to 2000 (sufficient for feedback)
- Use temperature 0.7 for balanced creativity and consistency
- Monitor token usage and optimize prompts

## Security Considerations

### Authentication and Authorization

**API Gateway Security:**
- Require AWS Signature Version 4 authentication for all API calls
- Integrate with Cognito User Pool for user authentication
- Implement custom authorizer Lambda to verify user identity

**Creator Ownership Validation:**
- Verify creator_id in request matches authenticated user
- Prevent unauthorized access to other creators' analysis results
- Implement row-level security in DynamoDB queries

### Data Protection

**Video Storage Security:**
- Enable S3 bucket encryption at rest (AES-256)
- Use presigned URLs with short expiration (15 minutes)
- Implement bucket policy to restrict access to Lambda role only
- Enable S3 versioning for accidental deletion protection

**Analysis Data Security:**
- Enable DynamoDB encryption at rest
- Use IAM roles with least privilege principle
- Implement field-level encryption for sensitive data (if any)

**Data Privacy:**
- Implement data retention policy (delete after 90 days)
- Provide creator ability to delete analysis results
- Comply with GDPR/CCPA data deletion requests

### Input Validation

**File Upload Validation:**
- Validate file extension and MIME type
- Enforce file size limits (1MB - 500MB)
- Scan uploaded files for malware (optional: integrate with antivirus service)

**API Input Validation:**
- Validate all input parameters (type, length, format)
- Sanitize user inputs to prevent injection attacks
- Implement rate limiting to prevent abuse

### Network Security

**VPC Configuration:**
- Deploy Lambda functions in VPC for network isolation
- Use VPC endpoints for AWS service access (S3, DynamoDB, Rekognition, etc.)
- Implement security groups to restrict traffic

**CORS Configuration:**
- Configure CORS headers to allow only frontend domain
- Restrict allowed methods to necessary operations (GET, POST)
- Implement CSRF protection

### Secrets Management

**API Keys and Credentials:**
- Store sensitive configuration in AWS Secrets Manager
- Use IAM roles instead of access keys where possible
- Rotate credentials regularly

**Bedrock Access:**
- Use IAM role with specific Bedrock model permissions
- Implement resource-based policies to restrict model access
- Monitor Bedrock usage for anomalies

## Dependencies

### AWS Services

**Required Services:**
- Amazon S3 (video storage)
- AWS Lambda (compute)
- Amazon API Gateway (REST API)
- Amazon DynamoDB (analysis results storage)
- Amazon Rekognition (visual analysis)
- Amazon Transcribe (speech-to-text)
- Amazon Comprehend (sentiment analysis)
- Amazon Bedrock (AI feedback generation with Nova 2 Lite)
- AWS IAM (permissions management)
- Amazon CloudWatch (logging and monitoring)

**Optional Services:**
- AWS Secrets Manager (secrets storage)
- Amazon CloudFront (CDN for frontend)
- AWS WAF (web application firewall)
- Amazon EventBridge (scheduled tasks)

### External Libraries

**Lambda Runtime Dependencies (Python):**
- boto3 (AWS SDK)
- botocore (AWS SDK core)
- json (standard library)
- re (standard library)
- datetime (standard library)
- uuid (standard library)

**Frontend Dependencies (React):**
- react (UI framework)
- react-router-dom (routing)
- axios (HTTP client)
- recharts (data visualization)
- react-dropzone (file upload)
- @aws-sdk/client-s3 (S3 upload)

### Infrastructure Requirements

**AWS Account Configuration:**
- AWS account with appropriate service limits
- IAM role for Lambda with required permissions
- S3 bucket with CORS configuration
- DynamoDB table with appropriate capacity
- API Gateway REST API with CORS enabled

**Region Requirements:**
- Primary region: ap-south-1 (Mumbai) for most services
- Bedrock region: us-east-1 (Virginia) for Nova 2 Lite model access
- Cross-region access configured for Bedrock

**Service Limits:**
- Lambda concurrent executions: 100+ (for parallel analyses)
- Rekognition concurrent jobs: 20+ per account
- Transcribe concurrent jobs: 100+ per account
- Comprehend requests: 20 TPS (transactions per second)
- Bedrock requests: 10 TPS for Nova 2 Lite

### Development Tools

**Required Tools:**
- AWS CLI (infrastructure management)
- Python 3.9+ (Lambda runtime)
- Node.js 18+ (frontend development)
- npm or yarn (package management)
- Git (version control)

**Recommended Tools:**
- AWS SAM CLI (local Lambda testing)
- Postman (API testing)
- VS Code (code editor)
- pytest (Python testing)
- jest (JavaScript testing)

## Implementation Notes

### Phased Rollout Strategy

**Phase 1: Core Infrastructure (Week 1)**
- Set up S3 bucket with CORS
- Create DynamoDB table
- Deploy Upload URL Generator Lambda
- Create API Gateway endpoints

**Phase 2: Visual Analysis (Week 2)**
- Implement Rekognition integration
- Deploy Analysis Orchestrator Lambda (visual only)
- Test face detection and object detection
- Implement visual quality scoring

**Phase 3: Speech Analysis (Week 3)**
- Implement Transcribe integration
- Add filler word detection
- Add pause pattern analysis
- Calculate clarity scores

**Phase 4: Sentiment & AI Feedback (Week 4)**
- Implement Comprehend integration
- Integrate Bedrock Nova 2 Lite
- Generate AI feedback
- Test end-to-end workflow

**Phase 5: Predictions & Dashboard (Week 5)**
- Implement performance prediction algorithm
- Build React dashboard UI
- Add data visualizations
- Implement polling mechanism

**Phase 6: Testing & Optimization (Week 6)**
- Comprehensive testing (unit, integration, property-based)
- Performance optimization
- Security hardening
- Documentation

### Migration from Existing System

**Current System:**
- Simple post-publication video analytics
- Basic metrics (views, likes, comments)
- Limited AI analysis

**Migration Strategy:**
- Deploy new system in parallel with existing system
- Add feature flag to enable new analysis for beta users
- Gradually migrate all users to new system
- Deprecate old system after 30 days

**Data Migration:**
- No data migration needed (new system, new data)
- Existing video analytics remain accessible
- New analysis starts fresh for all videos

### Monitoring and Alerting

**Key Metrics to Monitor:**
- Analysis success rate (target: >95%)
- Average analysis duration (target: <10 minutes)
- Lambda error rate (target: <1%)
- API Gateway 4xx/5xx errors (target: <2%)
- DynamoDB throttling events (target: 0)
- Bedrock throttling events (target: <5%)

**Alerts to Configure:**
- Analysis failure rate >5% (critical)
- Lambda timeout rate >2% (warning)
- DynamoDB write failures (critical)
- S3 upload failures >10% (warning)
- Bedrock API errors >10% (warning)

**Logging Strategy:**
- Log all API requests with request_id
- Log all AWS service calls with timing
- Log all errors with stack traces
- Use structured logging (JSON format)
- Retain logs for 30 days in CloudWatch

### Cost Estimation

**Monthly Cost Breakdown (for 1000 analyses):**
- S3 storage: $5 (100GB videos)
- Lambda executions: $20 (15-minute analyses)
- Rekognition: $50 (face detection, label detection, segment detection)
- Transcribe: $30 (speech-to-text)
- Comprehend: $10 (sentiment analysis)
- Bedrock Nova 2 Lite: $15 (AI feedback generation)
- DynamoDB: $5 (on-demand)
- API Gateway: $3 (API calls)
- Data transfer: $10 (S3 uploads/downloads)

**Total Estimated Cost: ~$150/month for 1000 analyses**

**Cost Optimization Strategies:**
- Use S3 lifecycle policies to reduce storage costs
- Implement caching to reduce redundant analyses
- Use reserved capacity for predictable workloads
- Monitor and optimize Lambda memory allocation
- Batch Comprehend requests where possible
