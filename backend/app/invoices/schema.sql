-- One row per processed document. Safe to run again: it only creates what is missing.
IF OBJECT_ID('dbo.documents') IS NULL
CREATE TABLE dbo.documents (
    id              uniqueidentifier NOT NULL, -- Also the name of the stored file.
    processed_at    datetime2(3)     NOT NULL, -- UTC
    file_name       nvarchar(255)    NOT NULL,
    file_extension  varchar(4)       NOT NULL,
    document_type   varchar(10)      NOT NULL,

    -- Copied from `result`, so the history can be listed without reading every result.
    supplier_name   nvarchar(400)    NULL,
    document_number nvarchar(100)    NULL,
    issue_date      date             NULL,
    currency        varchar(10)      NULL,
    total           decimal(18, 2)   NULL,
    failed_checks   tinyint          NOT NULL,

    result          nvarchar(max)    NOT NULL, -- The complete API response.

    CONSTRAINT pk_documents PRIMARY KEY NONCLUSTERED (id),
    CONSTRAINT ck_documents_file_extension CHECK (file_extension IN ('.pdf', '.png', '.jpg')),
    CONSTRAINT ck_documents_document_type CHECK (document_type IN ('invoice', 'receipt', 'other')),
    CONSTRAINT ck_documents_result CHECK (ISJSON(result) = 1),
    INDEX ix_documents_processed_at CLUSTERED (processed_at DESC)
);
