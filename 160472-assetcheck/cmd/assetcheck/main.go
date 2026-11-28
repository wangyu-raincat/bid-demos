package main

import (
	"encoding/csv"
	"encoding/json"
	"errors"
	"flag"
	"fmt"
	"io"
	"net"
	"os"
	"path/filepath"
	"strings"
	"time"

	"assetcheck/internal/asset"
)

var expectedCSVHeader = []string{
	"asset_id",
	"name",
	"type",
	"ip",
	"mac",
	"os",
	"owner",
	"department",
	"location",
	"purchase_date",
	"warranty_end",
	"status",
}

type stringListFlag []string

func (s *stringListFlag) String() string {
	return strings.Join(*s, ",")
}

func (s *stringListFlag) Set(value string) error {
	value = strings.TrimSpace(value)
	if value == "" {
		return errors.New("子网不能为空")
	}
	*s = append(*s, value)
	return nil
}

func main() {
	os.Exit(run(os.Args[1:], os.Stdout, os.Stderr))
}

func run(args []string, stdout, stderr io.Writer) int {
	fs := flag.NewFlagSet("assetcheck", flag.ContinueOnError)
	fs.SetOutput(stderr)

	var inputPath string
	var format string
	var subnets stringListFlag
	var jsonOut string
	var todayValue string

	fs.StringVar(&inputPath, "input", "", "输入的 CSV 或 JSON 文件路径（必填）")
	fs.StringVar(&format, "format", "", "输入格式：csv 或 json")
	fs.Var(&subnets, "subnet", "允许的 CIDR 子网，可重复指定")
	fs.StringVar(&jsonOut, "json-out", "", "JSON 报告输出路径")
	fs.StringVar(&todayValue, "today", "", "保修校验参考日期，格式 YYYY-MM-DD")

	fs.Usage = func() {
		fmt.Fprintln(stderr, "用法: assetcheck --input <path> [选项]")
		fmt.Fprintln(stderr, "选项:")
		fs.PrintDefaults()
	}

	if err := fs.Parse(args); err != nil {
		return 2
	}
	if fs.NArg() != 0 {
		fmt.Fprintf(stderr, "参数错误: 不支持的位置参数: %s\n", strings.Join(fs.Args(), " "))
		return 2
	}
	if strings.TrimSpace(inputPath) == "" {
		fmt.Fprintln(stderr, "参数错误: 必须指定 --input")
		return 2
	}

	inputFormat, err := resolveFormat(inputPath, format)
	if err != nil {
		fmt.Fprintf(stderr, "参数错误: %v\n", err)
		return 2
	}

	today, err := parseReferenceDate(todayValue)
	if err != nil {
		fmt.Fprintf(stderr, "参数错误: %v\n", err)
		return 2
	}

	for _, subnet := range subnets {
		if _, _, err := net.ParseCIDR(subnet); err != nil {
			fmt.Fprintf(stderr, "参数错误: 无效的子网 %q: %v\n", subnet, err)
			return 2
		}
	}

	records, err := loadRecords(inputPath, inputFormat)
	if err != nil {
		fmt.Fprintf(stderr, "读取输入失败: %v\n", err)
		return 2
	}

	findings := asset.Validate(records, asset.Options{
		Subnets: append([]string(nil), subnets...),
		Today:   today,
	})
	report := asset.NewReport(len(records), findings)

	if jsonOut != "" {
		if err := asset.WriteJSONReport(jsonOut, report); err != nil {
			fmt.Fprintf(stderr, "写入 JSON 报告失败: %v\n", err)
			return 2
		}
	}

	asset.WriteHumanReport(stdout, report)

	if report.Errors > 0 {
		return 1
	}
	return 0
}

func resolveFormat(path, override string) (string, error) {
	format := strings.ToLower(strings.TrimSpace(override))
	if format == "" {
		switch strings.ToLower(filepath.Ext(path)) {
		case ".csv":
			format = "csv"
		case ".json":
			format = "json"
		default:
			return "", errors.New("无法从文件扩展名判断格式，请使用 --format csv 或 --format json")
		}
	}

	if format != "csv" && format != "json" {
		return "", fmt.Errorf("不支持的格式 %q，仅支持 csv 或 json", format)
	}
	return format, nil
}

func parseReferenceDate(value string) (time.Time, error) {
	if strings.TrimSpace(value) == "" {
		now := time.Now()
		return time.Date(now.Year(), now.Month(), now.Day(), 0, 0, 0, 0, time.UTC), nil
	}

	today, err := time.Parse("2006-01-02", value)
	if err != nil {
		return time.Time{}, fmt.Errorf("--today 必须是 YYYY-MM-DD 格式: %w", err)
	}
	return today, nil
}

func loadRecords(path, format string) ([]asset.Record, error) {
	file, err := os.Open(path)
	if err != nil {
		return nil, err
	}
	defer file.Close()

	switch format {
	case "csv":
		return readCSV(file)
	case "json":
		return readJSON(file)
	default:
		return nil, fmt.Errorf("不支持的格式 %q", format)
	}
}

func readCSV(reader io.Reader) ([]asset.Record, error) {
	csvReader := csv.NewReader(reader)
	csvReader.FieldsPerRecord = len(expectedCSVHeader)

	header, err := csvReader.Read()
	if err != nil {
		if errors.Is(err, io.EOF) {
			return nil, errors.New("CSV 文件为空")
		}
		return nil, fmt.Errorf("读取 CSV 表头: %w", err)
	}

	if !equalStrings(header, expectedCSVHeader) {
		return nil, fmt.Errorf(
			"CSV 表头不正确，必须为: %s",
			strings.Join(expectedCSVHeader, ","),
		)
	}

	var records []asset.Record
	for {
		fields, err := csvReader.Read()
		if errors.Is(err, io.EOF) {
			break
		}
		if err != nil {
			return nil, fmt.Errorf("读取 CSV 数据行 %d: %w", len(records)+1, err)
		}

		records = append(records, asset.Record{
			AssetID:      fields[0],
			Name:         fields[1],
			Type:         fields[2],
			IP:           fields[3],
			MAC:          fields[4],
			OS:           fields[5],
			Owner:        fields[6],
			Department:   fields[7],
			Location:     fields[8],
			PurchaseDate: fields[9],
			WarrantyEnd:  fields[10],
			Status:       fields[11],
		})
	}

	return records, nil
}

func readJSON(reader io.Reader) ([]asset.Record, error) {
	decoder := json.NewDecoder(reader)
	decoder.DisallowUnknownFields()

	var records []asset.Record
	if err := decoder.Decode(&records); err != nil {
		return nil, fmt.Errorf("解析 JSON: %w", err)
	}
	if records == nil {
		return nil, errors.New("JSON 顶层必须是对象数组")
	}

	var trailing any
	if err := decoder.Decode(&trailing); !errors.Is(err, io.EOF) {
		if err == nil {
			return nil, errors.New("JSON 数组后存在多余内容")
		}
		return nil, fmt.Errorf("解析 JSON 尾部内容: %w", err)
	}

	return records, nil
}

func equalStrings(a, b []string) bool {
	if len(a) != len(b) {
		return false
	}
	for i := range a {
		if a[i] != b[i] {
			return false
		}
	}
	return true
}
