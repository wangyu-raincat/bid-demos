package asset

import (
	"encoding/json"
	"fmt"
	"io"
	"os"
)

type Report struct {
	TotalRows int       `json:"total_rows"`
	Errors    int       `json:"errors"`
	Warnings  int       `json:"warnings"`
	Findings  []Finding `json:"findings"`
}

func NewReport(totalRows int, findings []Finding) Report {
	report := Report{
		TotalRows: totalRows,
		Findings:  findings,
	}

	for _, finding := range findings {
		switch finding.Severity {
		case "error":
			report.Errors++
		case "warning":
			report.Warnings++
		}
	}

	return report
}

func WriteHumanReport(writer io.Writer, report Report) {
	fmt.Fprintln(writer, "资产清单校验报告")
	fmt.Fprintf(writer, "总行数: %d\n", report.TotalRows)
	fmt.Fprintf(writer, "错误数: %d\n", report.Errors)
	fmt.Fprintf(writer, "警告数: %d\n", report.Warnings)

	if len(report.Findings) == 0 {
		fmt.Fprintln(writer, "清单校验通过，未发现问题。")
		return
	}

	if report.Errors > 0 {
		fmt.Fprintln(writer, "错误:")
		writeFindingsBySeverity(writer, report.Findings, "error")
	}
	if report.Warnings > 0 {
		fmt.Fprintln(writer, "警告:")
		writeFindingsBySeverity(writer, report.Findings, "warning")
	}
}

func writeFindingsBySeverity(writer io.Writer, findings []Finding, severity string) {
	for _, finding := range findings {
		if finding.Severity != severity {
			continue
		}
		fmt.Fprintf(
			writer,
			"[行 %d] asset_id=%s 字段=%s %s: %s\n",
			finding.Row,
			finding.AssetID,
			finding.Field,
			finding.Code,
			finding.Message,
		)
	}
}

func WriteJSONReport(path string, report Report) error {
	data, err := json.MarshalIndent(report, "", "  ")
	if err != nil {
		return err
	}
	data = append(data, '\n')
	return os.WriteFile(path, data, 0o644)
}
