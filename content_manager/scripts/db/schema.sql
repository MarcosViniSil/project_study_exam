CREATE TABLE IF NOT EXISTS video_study(
	id          		SERIAL PRIMARY KEY,
	video_id 			VARCHAR(255) NOT NULL UNIQUE,
	audio_path  		TEXT,
	transcription_path  TEXT,
	summary_path 		TEXT,
	questions_path 		TEXT
);

CREATE TABLE IF NOT EXISTS tracking(
	id          		SERIAL PRIMARY KEY,
	video_study_id 		INTEGER NOT NULL,
	started_at			TIMESTAMP,
	end_at				TIMESTAMP,
	CONSTRAINT fk_video_study_id FOREIGN KEY(video_study_id) REFERENCES video_study(id)
);

CREATE TABLE IF NOT EXISTS execution(
	id          		SERIAL PRIMARY KEY,
	execution_type		VARCHAR(255),
	started_at			TIMESTAMP,
	end_at				TIMESTAMP,
	status				VARCHAR(255),
	error_description	TEXT
);

CREATE TABLE IF NOT EXISTS tracking_execution(
  tracking_id INTEGER REFERENCES tracking(id) ON UPDATE CASCADE,
  execution_id INTEGER REFERENCES execution(id) ON UPDATE CASCADE
);
